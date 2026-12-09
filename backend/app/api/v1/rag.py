import logging
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.dependencies import get_db
from app.dependencies.auth import get_current_user
from app.db.models.job import Job
from app.db.models.user import User
from app.schemas.common import APIResponse
from app.schemas.rag import (
    CompanyPreparationResponse,
    GroundedQuestionsRequest,
    GroundedQuestionsResponse,
    RAGSourceListItem,
    SemanticSearchRequest,
    SemanticSearchResponse,
    SourceIngestRequest,
    SourceIngestResponse,
)
from app.services.analytics_service import AnalyticsService
from app.services.rag.models import IngestionStatus, SourceType
from app.services.rag.rag_service import RAGService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["RAG / Company-Specific Interview Intelligence"])

# Global singleton RAGService
_rag_service = RAGService()


def get_rag_service() -> RAGService:
    return _rag_service


@router.post(
    "/sources",
    response_model=APIResponse[SourceIngestResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Ingest and index a job description or company document",
)
async def ingest_source(
    payload: SourceIngestRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
) -> APIResponse[SourceIngestResponse]:
    """Ingest, validate, chunk, embed, index, and persist a company context source strictly scoped to the user."""
    try:
        job, status_result, message, chunks = await rag.ingest_source(
            user_id=current_user.id,
            title=payload.title,
            company=payload.company,
            source_type=payload.source_type,
            raw_text=payload.raw_text,
            db=db,
            seniority_level=payload.seniority_level,
        )
        await db.commit()

        if status_result == IngestionStatus.INSUFFICIENT_CONTENT:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=message,
            )

        parsed = job.parsed_requirements if job else {}
        req_count = len(parsed.get("requirements", []))
        chunk_count = len(chunks) if chunks else parsed.get("rag", {}).get("chunk_count", 0)

        data = SourceIngestResponse(
            source_id=str(job.id) if job else "",
            title=job.title if job else payload.title,
            company=job.company if job else payload.company,
            status=status_result,
            message=message,
            chunk_count=chunk_count,
            requirements_count=req_count,
            created_at=job.created_at if job else None,
        )
        return APIResponse(
            success=True,
            data=data,
            message=message,
        )
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        ) from ve
    except HTTPException:
        raise
    except Exception as e:
        logger.error("RAG Ingestion failure for user %s: %s", current_user.id, e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process and index document.",
        ) from e


@router.get(
    "/sources",
    response_model=APIResponse[list[RAGSourceListItem]],
    summary="List all indexed company context sources for the authenticated user",
)
async def list_sources(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[list[RAGSourceListItem]]:
    """Retrieve all context sources owned by the authenticated candidate."""
    stmt = select(Job).where(Job.user_id == current_user.id).order_by(Job.created_at.desc())
    res = await db.execute(stmt)
    jobs = res.scalars().all()

    items: list[RAGSourceListItem] = []
    for j in jobs:
        parsed = j.parsed_requirements or {}
        rag_data = parsed.get("rag", {})
        items.append(
            RAGSourceListItem(
                source_id=str(j.id),
                title=j.title,
                company=j.company,
                seniority_level=j.seniority_level.value,
                source_type=rag_data.get("source_type", SourceType.JOB_DESCRIPTION.value),
                status=rag_data.get("status", IngestionStatus.INDEXED.value),
                chunk_count=rag_data.get("chunk_count", 0),
                requirements_count=len(parsed.get("requirements", [])),
                created_at=j.created_at,
            )
        )

    return APIResponse(
        success=True,
        data=items,
        message=f"Retrieved {len(items)} context sources.",
    )


@router.get(
    "/sources/{source_id}",
    response_model=APIResponse[dict[str, Any]],
    summary="Get detailed source information and extracted requirement matrix",
)
async def get_source_details(
    source_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[dict[str, Any]]:
    """Get single source metadata with strict user authorization."""
    try:
        source_uuid = uuid.UUID(source_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid source UUID format.")

    stmt = select(Job).where(Job.id == source_uuid, Job.user_id == current_user.id)
    res = await db.execute(stmt)
    job = res.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found or access denied.")

    parsed = job.parsed_requirements or {}
    data = {
        "source_id": str(job.id),
        "title": job.title,
        "company": job.company,
        "seniority_level": job.seniority_level.value,
        "raw_description": job.raw_description,
        "requirements": parsed.get("requirements", []),
        "rag": parsed.get("rag", {}),
        "created_at": job.created_at.isoformat(),
    }

    return APIResponse(success=True, data=data, message="Source details retrieved successfully.")


@router.delete(
    "/sources/{source_id}",
    response_model=APIResponse[dict[str, str]],
    summary="Delete an ingested context source",
)
async def delete_source(
    source_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
) -> APIResponse[dict[str, str]]:
    """Delete a context source and purge it from the vector store."""
    try:
        source_uuid = uuid.UUID(source_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid source UUID format.")

    stmt = select(Job).where(Job.id == source_uuid, Job.user_id == current_user.id)
    res = await db.execute(stmt)
    job = res.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found or access denied.")

    await db.delete(job)
    await db.commit()

    rag.vector_store.remove_source(user_id=current_user.id, source_id=str(source_uuid))

    return APIResponse(
        success=True,
        data={"source_id": source_id},
        message="Context source deleted successfully.",
    )


@router.post(
    "/search",
    response_model=APIResponse[SemanticSearchResponse],
    summary="Semantic search across user's company context sources",
)
async def semantic_search(
    payload: SemanticSearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
) -> APIResponse[SemanticSearchResponse]:
    """Search user's chunks using semantic similarity with verifiable citations."""
    citations, confidence, summary = await rag.search(
        user_id=current_user.id,
        query=payload.query,
        db=db,
        top_k=payload.top_k,
        min_relevance_threshold=payload.min_relevance_threshold,
        source_id=payload.source_id,
    )

    data = SemanticSearchResponse(
        query=payload.query,
        confidence=confidence,
        summary=summary,
        citations=[c.to_dict() for c in citations],
    )

    return APIResponse(success=True, data=data, message=summary)


@router.post(
    "/preparation",
    response_model=APIResponse[CompanyPreparationResponse],
    summary="Generate comprehensive company-specific preparation package",
)
async def get_company_preparation(
    source_id: str = Query(..., description="ID of the job description or document"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
) -> APIResponse[CompanyPreparationResponse]:
    """Generate company preparation package linking job requirements to candidate's demonstrated performance."""
    try:
        # Retrieve candidate intelligence and longitudinal profile from Phase 13
        analytics_service = AnalyticsService()
        longitudinal = await analytics_service.get_longitudinal_profile(db=db, user_id=current_user.id)

        strengths = [s.to_dict() for s in (longitudinal.recurring_strengths or [])]
        weaknesses = [w.to_dict() for w in (longitudinal.recurring_weaknesses or [])]

        scores: dict[str, float] = {}
        for comp in (longitudinal.competency_progression or []):
            scores[comp.dimension] = float(comp.average_score)

        report_dict = await rag.get_company_preparation_report(
            user_id=current_user.id,
            source_id=source_id,
            db=db,
            candidate_strengths=strengths,
            candidate_weaknesses=weaknesses,
            historical_scores=scores,
        )

        data = CompanyPreparationResponse(**report_dict)
        return APIResponse(success=True, data=data, message="Company preparation report generated successfully.")
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve)) from ve
    except Exception as e:
        logger.error("Preparation report generation failure: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate preparation report.",
        ) from e


@router.post(
    "/questions",
    response_model=APIResponse[GroundedQuestionsResponse],
    summary="Generate grounded interview questions with source citations",
)
async def generate_grounded_questions(
    payload: GroundedQuestionsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    rag: RAGService = Depends(get_rag_service),
) -> APIResponse[GroundedQuestionsResponse]:
    """Generate structured questions grounded in company sources with citation links."""
    analytics_service = AnalyticsService()
    longitudinal = await analytics_service.get_longitudinal_profile(db=db, user_id=current_user.id)
    weaknesses = [w.to_dict() for w in (longitudinal.recurring_weaknesses or [])]

    grounded_qs = await rag.generate_grounded_questions(
        user_id=current_user.id,
        role=payload.role,
        seniority=payload.seniority,
        difficulty=payload.difficulty,
        db=db,
        source_id=payload.source_id,
        count=payload.count,
        candidate_weaknesses=weaknesses,
    )

    data = GroundedQuestionsResponse(
        role=payload.role,
        source_id=payload.source_id,
        questions=[q.to_dict() for q in grounded_qs],
    )

    return APIResponse(
        success=True,
        data=data,
        message=f"Generated {len(grounded_qs)} interview questions with source grounding.",
    )
