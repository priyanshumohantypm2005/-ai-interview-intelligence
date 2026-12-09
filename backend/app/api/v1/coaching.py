"""API Endpoints for Phase 17: Communication Analysis & Adaptive Coaching."""

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.db.dependencies import get_db
from app.db.models.interview import Interview
from app.db.models.user import User
from app.db.types import InterviewStatus
from app.dependencies.auth import get_current_user
from app.schemas.coaching import (
    BeforeAfterCoachingSchema,
    CoachingProfileResponse,
    CoachingRecommendationSchema,
    CoachingRecommendationsResponse,
    CommunicationAnalysisResponse,
    CommunicationDimensionSchema,
    FillerAnalysisSchema,
    LinguisticSignalsSchema,
    LongitudinalCommunicationTrendSchema,
    QuestionCommunicationSchema,
    StructureAnalysisSchema,
)
from app.schemas.common import APIResponse
from app.services.coaching.coaching_engine import adaptive_coaching_engine
from app.services.coaching.models import CommunicationAnalysisResult

logger = logging.getLogger("ai_interview_intelligence.coaching_api")

router = APIRouter(prefix="/coaching", tags=["Communication Analysis & Adaptive Coaching"])


def _map_analysis_to_response(result: CommunicationAnalysisResult) -> CommunicationAnalysisResponse:
    """Map internal domain result to Pydantic API response schema."""
    return CommunicationAnalysisResponse(
        interview_id=result.interview_id,
        candidate_id=result.candidate_id,
        overall_communication_score=result.overall_communication_score,
        dimensions=[
            CommunicationDimensionSchema(
                dimension_name=d.dimension_name,
                score=d.score,
                weight=d.weight,
                level=d.level,
                evidence=d.evidence,
                explanation=d.explanation,
                classification=d.classification,
            )
            for d in result.dimensions
        ],
        question_analyses=[
            QuestionCommunicationSchema(
                question_id=qa.question_id,
                question_order=qa.question_order,
                question_text=qa.question_text,
                category=qa.category,
                candidate_answer=qa.candidate_answer,
                duration_seconds=qa.duration_seconds,
                overall_communication_score=qa.overall_communication_score,
                dimensions=[
                    CommunicationDimensionSchema(
                        dimension_name=d.dimension_name,
                        score=d.score,
                        weight=d.weight,
                        level=d.level,
                        evidence=d.evidence,
                        explanation=d.explanation,
                        classification=d.classification,
                    )
                    for d in qa.dimensions
                ],
                structure=StructureAnalysisSchema(
                    detected_structure=qa.structure.detected_structure,
                    confidence=qa.structure.confidence,
                    components_detected=qa.structure.components_detected,
                    missing_components=qa.structure.missing_components,
                    supporting_evidence=qa.structure.supporting_evidence,
                    evidence_classification=qa.structure.evidence_classification,
                    structural_feedback=qa.structure.structural_feedback,
                ),
                fillers=FillerAnalysisSchema(
                    total_fillers=qa.fillers.total_fillers,
                    filler_rate_per_100=qa.fillers.filler_rate_per_100,
                    top_fillers=qa.fillers.top_fillers,
                    cadence_wpm=qa.fillers.cadence_wpm,
                    examples_with_context=qa.fillers.examples_with_context,
                    classification=qa.fillers.classification,
                    feedback=qa.fillers.feedback,
                ),
                signals=LinguisticSignalsSchema(
                    word_count=qa.signals.word_count,
                    sentence_count=qa.signals.sentence_count,
                    avg_sentence_length=qa.signals.avg_sentence_length,
                    repetition_ratio=qa.signals.repetition_ratio,
                    repeated_phrases=qa.signals.repeated_phrases,
                    active_voice_ratio=qa.signals.active_voice_ratio,
                    first_person_ownership_ratio=qa.signals.first_person_ownership_ratio,
                    vague_term_count=qa.signals.vague_term_count,
                    vague_terms_found=qa.signals.vague_terms_found,
                    unsupported_claim_count=qa.signals.unsupported_claim_count,
                    filler_count=qa.signals.filler_count,
                    filler_rate_per_100_words=qa.signals.filler_rate_per_100_words,
                    cadence_wpm=qa.signals.cadence_wpm,
                    directness_score_hint=qa.signals.directness_score_hint,
                ),
                strengths=qa.strengths,
                growth_areas=qa.growth_areas,
            )
            for qa in result.question_analyses
        ],
        aggregate_structure_distribution=result.aggregate_structure_distribution,
        aggregate_filler_summary=FillerAnalysisSchema(
            total_fillers=result.aggregate_filler_summary.total_fillers,
            filler_rate_per_100=result.aggregate_filler_summary.filler_rate_per_100,
            top_fillers=result.aggregate_filler_summary.top_fillers,
            cadence_wpm=result.aggregate_filler_summary.cadence_wpm,
            examples_with_context=result.aggregate_filler_summary.examples_with_context,
            classification=result.aggregate_filler_summary.classification,
            feedback=result.aggregate_filler_summary.feedback,
        ),
        top_strengths=result.top_strengths,
        top_weaknesses=result.top_weaknesses,
        priority_improvement_area=result.priority_improvement_area,
        recommendations=[
            CoachingRecommendationSchema(
                recommendation_id=r.recommendation_id,
                category=r.category,
                title=r.title,
                issue_description=r.issue_description,
                recommendation_text=r.recommendation_text,
                why_generated=r.why_generated,
                priority_score=r.priority_score,
                priority_level=r.priority_level,
                recommended_exercise=r.recommended_exercise,
                before_after_example=BeforeAfterCoachingSchema(
                    original_pattern=r.before_after_example.original_pattern,
                    detected_issue=r.before_after_example.detected_issue,
                    coaching_rule=r.before_after_example.coaching_rule,
                    recommended_structure=r.before_after_example.recommended_structure,
                    improved_example=r.before_after_example.improved_example,
                    is_illustrative_example=r.before_after_example.is_illustrative_example,
                )
                if r.before_after_example
                else None,
                evidence_classification=r.evidence_classification,
                rag_context_grounded=r.rag_context_grounded,
                rag_citation=r.rag_citation,
            )
            for r in result.recommendations
        ],
        longitudinal_trends=[
            LongitudinalCommunicationTrendSchema(
                metric_name=t.metric_name,
                current_value=t.current_value,
                previous_value=t.previous_value,
                change_value=t.change_value,
                trend_direction=t.trend_direction,
                target_value=t.target_value,
            )
            for t in result.longitudinal_trends
        ],
        rag_guidance=result.rag_guidance,
        security_notice=result.security_notice,
    )


@router.get(
    "/communication/{interview_id}",
    response_model=APIResponse[CommunicationAnalysisResponse],
    summary="Get Interview Communication Analysis",
    description="Retrieve deep evidence-based communication analysis, answer structures, and verbal signals for an interview.",
)
async def get_interview_communication_analysis(
    interview_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CommunicationAnalysisResponse]:
    """Retrieve full communication analysis and adaptive coaching directives for an interview."""
    try:
        uuid.UUID(str(interview_id))
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid UUID format for interview_id '{interview_id}'.",
        )

    try:
        analysis = await adaptive_coaching_engine.analyze_interview(
            interview_id=interview_id,
            user_id=str(current_user.id),
            db=db,
        )
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e.message))

    return APIResponse(
        success=True,
        data=_map_analysis_to_response(analysis),
        message="Interview communication analysis generated successfully.",
    )


@router.post(
    "/analyze/{interview_id}",
    response_model=APIResponse[CommunicationAnalysisResponse],
    summary="Trigger Communication Analysis",
    description="Trigger on-demand communication analysis and adaptive coaching synthesis for an interview.",
)
async def trigger_communication_analysis(
    interview_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CommunicationAnalysisResponse]:
    """Trigger or refresh communication analysis for a completed or in-progress interview."""
    return await get_interview_communication_analysis(
        interview_id=interview_id,
        current_user=current_user,
        db=db,
    )


@router.get(
    "/profile",
    response_model=APIResponse[CoachingProfileResponse],
    summary="Get Candidate Coaching Profile",
    description="Retrieve candidate's longitudinal communication profile and recurring strengths/weaknesses.",
)
async def get_candidate_coaching_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CoachingProfileResponse]:
    """Synthesize candidate-wide communication metrics across historical interviews."""
    # Find user's latest interview
    stmt = (
        select(Interview)
        .where(Interview.user_id == current_user.id)
        .order_by(desc(Interview.created_at))
        .limit(1)
    )
    res = await db.execute(stmt)
    latest_iv = res.scalar_one_or_none()

    if not latest_iv:
        return APIResponse(
            success=True,
            data=CoachingProfileResponse(
                candidate_id=str(current_user.id),
                overall_communication_readiness=78.0,
                strengths=["Direct technical engagement with question requirements."],
                weaknesses=["Practice concluding responses with measurable business impact (STAR)."],
                structure_discipline_rate=65.0,
                avg_filler_rate=2.8,
                longitudinal_trends=[
                    LongitudinalCommunicationTrendSchema(
                        metric_name="Overall Communication",
                        current_value=78.0,
                        trend_direction="STABLE",
                    )
                ],
                top_priority_recommendation=None,
            ),
            message="Coaching profile baseline initialized.",
        )

    analysis = await adaptive_coaching_engine.analyze_interview(
        interview_id=str(latest_iv.id),
        user_id=str(current_user.id),
        db=db,
    )

    star_count = analysis.aggregate_structure_distribution.get("STAR", 0) + analysis.aggregate_structure_distribution.get("PAR", 0)
    tot_answers = len(analysis.question_analyses)
    discipline_rate = round((star_count / max(1, tot_answers)) * 100.0, 1)

    top_rec = None
    if analysis.recommendations:
        r = analysis.recommendations[0]
        top_rec = CoachingRecommendationSchema(
            recommendation_id=r.recommendation_id,
            category=r.category,
            title=r.title,
            issue_description=r.issue_description,
            recommendation_text=r.recommendation_text,
            why_generated=r.why_generated,
            priority_score=r.priority_score,
            priority_level=r.priority_level,
            recommended_exercise=r.recommended_exercise,
            before_after_example=BeforeAfterCoachingSchema(
                original_pattern=r.before_after_example.original_pattern,
                detected_issue=r.before_after_example.detected_issue,
                coaching_rule=r.before_after_example.coaching_rule,
                recommended_structure=r.before_after_example.recommended_structure,
                improved_example=r.before_after_example.improved_example,
            )
            if r.before_after_example
            else None,
        )

    return APIResponse(
        success=True,
        data=CoachingProfileResponse(
            candidate_id=str(current_user.id),
            overall_communication_readiness=analysis.overall_communication_score,
            strengths=analysis.top_strengths,
            weaknesses=analysis.top_weaknesses,
            structure_discipline_rate=discipline_rate,
            avg_filler_rate=analysis.aggregate_filler_summary.filler_rate_per_100,
            longitudinal_trends=[
                LongitudinalCommunicationTrendSchema(
                    metric_name=t.metric_name,
                    current_value=t.current_value,
                    previous_value=t.previous_value,
                    change_value=t.change_value,
                    trend_direction=t.trend_direction,
                )
                for t in analysis.longitudinal_trends
            ],
            top_priority_recommendation=top_rec,
        ),
        message="Candidate coaching profile retrieved successfully.",
    )


@router.get(
    "/recommendations",
    response_model=APIResponse[CoachingRecommendationsResponse],
    summary="Get Prioritized Coaching Recommendations",
    description="Retrieve all prioritized adaptive coaching directives for the candidate.",
)
async def get_coaching_recommendations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> APIResponse[CoachingRecommendationsResponse]:
    """Retrieve prioritized coaching recommendations based on candidate's latest session."""
    stmt = (
        select(Interview)
        .where(Interview.user_id == current_user.id)
        .order_by(desc(Interview.created_at))
        .limit(1)
    )
    res = await db.execute(stmt)
    latest_iv = res.scalar_one_or_none()

    if not latest_iv:
        return APIResponse(
            success=True,
            data=CoachingRecommendationsResponse(
                candidate_id=str(current_user.id),
                recommendations=[],
                priority_focus="Complete your first mock interview to unlock personalized communication coaching.",
                total_recommendations=0,
            ),
            message="No interviews found for recommendations.",
        )

    analysis = await adaptive_coaching_engine.analyze_interview(
        interview_id=str(latest_iv.id),
        user_id=str(current_user.id),
        db=db,
    )

    recs = [
        CoachingRecommendationSchema(
            recommendation_id=r.recommendation_id,
            category=r.category,
            title=r.title,
            issue_description=r.issue_description,
            recommendation_text=r.recommendation_text,
            why_generated=r.why_generated,
            priority_score=r.priority_score,
            priority_level=r.priority_level,
            recommended_exercise=r.recommended_exercise,
            before_after_example=BeforeAfterCoachingSchema(
                original_pattern=r.before_after_example.original_pattern,
                detected_issue=r.before_after_example.detected_issue,
                coaching_rule=r.before_after_example.coaching_rule,
                recommended_structure=r.before_after_example.recommended_structure,
                improved_example=r.before_after_example.improved_example,
            )
            if r.before_after_example
            else None,
            evidence_classification=r.evidence_classification,
            rag_context_grounded=r.rag_context_grounded,
            rag_citation=r.rag_citation,
        )
        for r in analysis.recommendations
    ]

    return APIResponse(
        success=True,
        data=CoachingRecommendationsResponse(
            candidate_id=str(current_user.id),
            recommendations=recs,
            priority_focus=analysis.priority_improvement_area,
            total_recommendations=len(recs),
        ),
        message="Prioritized coaching recommendations retrieved successfully.",
    )
