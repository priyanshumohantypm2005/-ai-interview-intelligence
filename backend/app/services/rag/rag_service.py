import hashlib
import logging
import uuid
from typing import Any, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.models.job import Job
from app.db.types import ExperienceLevel
from app.services.rag.chunker import DocumentChunker
from app.services.rag.embeddings import EmbeddingService
from app.services.rag.job_intelligence import JobIntelligenceService
from app.services.rag.models import (
    DocumentChunk,
    GroundedQuestion,
    IngestionStatus,
    QuestionGroundingLevel,
    RetrievalConfidence,
    SourceCitation,
    SourceType,
)
from app.services.rag.prompt_safety import PromptSafetyService
from app.services.rag.vector_store import VectorStore

logger = logging.getLogger(__name__)


class RAGService:
    """Production-grade Retrieval-Augmented Generation service managing company context, search, and question grounding."""

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.embedding_service = embedding_service or EmbeddingService(self.settings)
        self.vector_store = vector_store or VectorStore()
        self.max_doc_size = getattr(self.settings, "RAG_MAX_DOCUMENT_SIZE_BYTES", 1_000_000)
        self.default_relevance_threshold = getattr(self.settings, "RAG_RELEVANCE_THRESHOLD", 0.45)
        self.default_top_k = getattr(self.settings, "RAG_TOP_K", 4)

    @staticmethod
    def compute_document_hash(text: str) -> str:
        """Compute SHA-256 fingerprint of normalized text."""
        norm = DocumentChunker.normalize_text(text)
        return hashlib.sha256(norm.encode("utf-8")).hexdigest()

    async def ingest_source(
        self,
        user_id: uuid.UUID,
        title: str,
        company: str | None,
        source_type: SourceType,
        raw_text: str,
        db: AsyncSession,
        seniority_level: ExperienceLevel = ExperienceLevel.MID,
    ) -> tuple[Job | None, IngestionStatus, str, list[DocumentChunk]]:
        """Ingest, validate, chunk, embed, index, and persist a company context document."""
        # 1. Size Validation
        if len(raw_text.encode("utf-8")) > self.max_doc_size:
            raise ValueError(
                f"Document size ({len(raw_text.encode('utf-8'))} bytes) exceeds maximum allowed size ({self.max_doc_size} bytes)"
            )

        # 2. Content Emptiness Validation
        normalized = DocumentChunker.normalize_text(raw_text)
        if not normalized or len(normalized) < 20:
            return None, IngestionStatus.INSUFFICIENT_CONTENT, "Document text is empty or insufficient for indexing.", []

        doc_hash = self.compute_document_hash(raw_text)

        # 3. Duplicate Detection for this user
        existing_stmt = select(Job).where(Job.user_id == user_id)
        res = await db.execute(existing_stmt)
        user_jobs = res.scalars().all()

        for ej in user_jobs:
            parsed = ej.parsed_requirements or {}
            if parsed.get("rag", {}).get("document_hash") == doc_hash:
                # Duplicate detected
                return ej, IngestionStatus.DUPLICATE, f"Identical document already indexed under '{ej.title}' (ID: {ej.id})", []

        # 4. Chunking
        temp_source_id = str(uuid.uuid4())
        chunks = DocumentChunker.chunk_document(
            source_id=temp_source_id,
            source_title=title,
            company=company,
            source_type=source_type,
            raw_text=raw_text,
        )

        if not chunks:
            return None, IngestionStatus.INSUFFICIENT_CONTENT, "No valid semantic chunks could be extracted.", []

        # 5. Embedding Generation
        chunk_texts = [c.text for c in chunks]
        embeddings = await self.embedding_service.embed_chunks(chunk_texts)

        for chunk, emb in zip(chunks, embeddings):
            chunk.embedding = emb

        # 6. Extract Requirements Matrix
        requirements = JobIntelligenceService.extract_requirements(raw_text, role_title=title)

        # 7. Persist in Job entity
        job = Job(
            id=uuid.UUID(temp_source_id),
            user_id=user_id,
            title=title,
            company=company,
            seniority_level=seniority_level,
            raw_description=raw_text,
            parsed_requirements={
                "requirements": [r.to_dict() for r in requirements],
                "rag": {
                    "version": "1.0",
                    "source_type": source_type.value,
                    "document_hash": doc_hash,
                    "status": IngestionStatus.INDEXED.value,
                    "chunk_count": len(chunks),
                    "chunks": [c.to_dict() for c in chunks],
                },
            },
        )

        db.add(job)
        await db.flush()

        # 8. Index into Vector Store
        self.vector_store.index_chunks(user_id=user_id, source_id=str(job.id), chunks=chunks)

        return (
            job,
            IngestionStatus.INDEXED,
            f"Successfully indexed '{title}' ({len(chunks)} chunks, {len(requirements)} requirements extracted).",
            chunks,
        )

    async def search(
        self,
        user_id: uuid.UUID,
        query: str,
        db: AsyncSession,
        top_k: int | None = None,
        min_relevance_threshold: float | None = None,
        source_id: str | None = None,
    ) -> tuple[list[SourceCitation], RetrievalConfidence, str]:
        """Perform semantic search across user's ingested sources, enforcing data isolation and relevance threshold."""
        clean_query = PromptSafetyService.sanitize_query(query)
        if not clean_query:
            return [], RetrievalConfidence.INSUFFICIENT_CONTEXT, "Query string was empty after sanitization."

        k = top_k or self.default_top_k
        threshold = min_relevance_threshold or self.default_relevance_threshold

        query_vec = await self.embedding_service.embed_query(clean_query)
        top_chunks, confidence = await self.vector_store.search(
            user_id=user_id,
            query_vector=query_vec,
            db=db,
            top_k=k,
            min_relevance_threshold=threshold,
            source_id=source_id,
        )

        citations: list[SourceCitation] = []
        for chunk, score in top_chunks:
            # Create verifiable citation with excerpt around query keywords if possible
            lower_text = chunk.text.lower()
            query_words = [w for w in clean_query.lower().split() if len(w) > 3]
            match_idx = -1
            for qw in query_words:
                idx = lower_text.find(qw)
                if idx != -1:
                    match_idx = idx
                    break

            if match_idx != -1 and len(chunk.text) > 350:
                start = max(0, match_idx - 60)
                end = min(len(chunk.text), match_idx + 260)
                prefix = "..." if start > 0 else ""
                suffix = "..." if end < len(chunk.text) else ""
                excerpt = f"{prefix}{chunk.text[start:end].strip()}{suffix}"
            else:
                excerpt = chunk.text[:350] + ("..." if len(chunk.text) > 350 else "")

            citation = SourceCitation(
                citation_id=f"cite_{chunk.chunk_id}",
                source_id=chunk.source_id,
                source_title=chunk.source_title,
                section=chunk.section_header,
                excerpt=excerpt,
                relevance_score=score,
                source_type=chunk.source_type,
            )
            citations.append(citation)

        if confidence == RetrievalConfidence.INSUFFICIENT_CONTEXT:
            summary = "Insufficient relevant context found in your indexed documents for this query."
        else:
            summary = f"Retrieved {len(citations)} relevant citations with {confidence.value} confidence."

        return citations, confidence, summary

    async def generate_grounded_questions(
        self,
        user_id: uuid.UUID,
        role: str,
        seniority: str,
        difficulty: str,
        db: AsyncSession,
        source_id: str | None = None,
        count: int = 3,
        candidate_weaknesses: list[dict[str, Any]] | None = None,
    ) -> list[GroundedQuestion]:
        """Generate structured interview questions grounded in retrieved context and aligned with candidate weaknesses."""
        # Query for relevant role/architecture chunks
        query_text = f"{role} {seniority} architecture scalability system design engineering requirements"
        citations, confidence, _ = await self.search(
            user_id=user_id,
            query=query_text,
            db=db,
            top_k=count * 2,
            source_id=source_id,
        )

        weakness_list = candidate_weaknesses or []
        grounded_questions: list[GroundedQuestion] = []

        # If we have genuine retrieved context with citations
        if citations and confidence != RetrievalConfidence.INSUFFICIENT_CONTEXT:
            for idx in range(min(count, len(citations))):
                cite = citations[idx]
                q_id = f"rag_q_{idx + 1}_{uuid.uuid4().hex[:6]}"

                # Check if this citation touches a known candidate weakness
                matched_weakness = None
                for w in weakness_list:
                    w_text = w.get("weakness", "").lower()
                    if any(term in cite.excerpt.lower() for term in w_text.split()):
                        matched_weakness = w.get("weakness")
                        break

                # Generate grounded scenario
                if "distributed" in cite.excerpt.lower() or "scale" in cite.excerpt.lower() or "microservice" in cite.excerpt.lower():
                    q_text = (
                        f"Based on {cite.source_title}'s emphasis on {cite.section.lower()}, "
                        f"walk through how you would architect a resilient, high-throughput service handling peak traffic surges. "
                        f"Specifically address data partitioning and failure recovery."
                    )
                    category = "Technical Depth"
                    q_type = "system_design"
                elif "data" in cite.excerpt.lower() or "sql" in cite.excerpt.lower() or "redis" in cite.excerpt.lower():
                    q_text = (
                        f"In the context of {cite.source_title}'s data tier requirements, "
                        f"explain how you would structure caching and consistency guarantees between your primary datastore and in-memory caches."
                    )
                    category = "Problem Solving"
                    q_type = "system_design"
                elif "mentorship" in cite.excerpt.lower() or "lead" in cite.excerpt.lower() or "team" in cite.excerpt.lower():
                    q_text = (
                        f"Reflecting {cite.source_title}'s technical leadership expectations, "
                        f"describe a situation where you aligned multiple engineering teams on a contentious architectural decision."
                    )
                    category = "Behavioral & Leadership"
                    q_type = "behavioral"
                else:
                    q_text = (
                        f"Addressing the requirements outlined in {cite.source_title} ({cite.section}), "
                        f"how would you evaluate the primary operational trade-offs and testing strategies for this component?"
                    )
                    category = "Technical Depth"
                    q_type = "system_design"

                rationale = (
                    f"Directly derived from {cite.source_title} section '{cite.section}' "
                    f"(relevance: {int(cite.relevance_score * 100)}%)."
                )
                if matched_weakness:
                    rationale += f" Specifically targets candidate's historical growth area in '{matched_weakness}'."

                grounded_questions.append(
                    GroundedQuestion(
                        question_id=q_id,
                        question=q_text,
                        question_type=q_type,
                        competency=category,
                        difficulty=difficulty.title(),
                        grounding_level=QuestionGroundingLevel.DIRECTLY_GROUNDED,
                        rationale=rationale,
                        citations=[cite],
                        target_weakness=matched_weakness,
                    )
                )

        # Fallback to general questions if no or insufficient citations
        if len(grounded_questions) < count:
            remaining = count - len(grounded_questions)
            general_templates = [
                (
                    f"For a {seniority} {role} role, explain how you approach decomposing a monolithic service into decoupled, event-driven components without data loss.",
                    "system_design",
                    "Technical Depth",
                ),
                (
                    f"Describe a challenging production incident you investigated in a {role} capacity. Walk through telemetry analysis, mitigation, and post-mortem prevention.",
                    "debugging",
                    "Problem Solving",
                ),
                (
                    f"How do you frame technical trade-offs between delivery speed and architectural tech debt when presenting roadmap proposals to stakeholders?",
                    "communication",
                    "Clarity & Structure",
                ),
            ]

            for idx, (gen_text, gen_type, gen_comp) in enumerate(general_templates[:remaining], start=len(grounded_questions) + 1):
                grounded_questions.append(
                    GroundedQuestion(
                        question_id=f"gen_q_{idx}_{uuid.uuid4().hex[:6]}",
                        question=gen_text,
                        question_type=gen_type,
                        competency=gen_comp,
                        difficulty=difficulty.title(),
                        grounding_level=QuestionGroundingLevel.GENERAL,
                        rationale="This question is based on general interview engineering standards and was not grounded in company-specific sources.",
                        citations=[],
                        target_weakness=None,
                    )
                )

        return grounded_questions

    async def get_company_preparation_report(
        self,
        user_id: uuid.UUID,
        source_id: str,
        db: AsyncSession,
        candidate_strengths: list[dict[str, Any]] | None = None,
        candidate_weaknesses: list[dict[str, Any]] | None = None,
        historical_scores: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        """Compile comprehensive company-specific preparation package with requirements, match, and questions."""
        # 1. Enforce strict user authorization
        job_uuid = uuid.UUID(source_id) if isinstance(source_id, str) else source_id
        stmt = select(Job).where(Job.id == job_uuid, Job.user_id == user_id)
        res = await db.execute(stmt)
        job = res.scalar_one_or_none()

        if not job:
            raise ValueError("Source document not found or access denied.")

        parsed = job.parsed_requirements or {}
        raw_reqs = parsed.get("requirements", [])
        requirements = [
            JobIntelligenceService.extract_requirements(job.raw_description, role_title=job.title)
        ]
        # Flatten if needed
        req_objs = requirements[0] if requirements else []

        # 2. Personalized match
        match = JobIntelligenceService.match_candidate_profile(
            requirements=req_objs,
            candidate_strengths=candidate_strengths,
            candidate_weaknesses=candidate_weaknesses,
            historical_scores=historical_scores,
        )

        # 3. Grounded Questions
        grounded_qs = await self.generate_grounded_questions(
            user_id=user_id,
            role=job.title,
            seniority=job.seniority_level.value,
            difficulty="Hard" if job.seniority_level in (ExperienceLevel.SENIOR, ExperienceLevel.LEAD) else "Medium",
            db=db,
            source_id=str(job.id),
            count=3,
            candidate_weaknesses=candidate_weaknesses,
        )

        # 4. Citations list for review
        citations: list[dict[str, Any]] = []
        for q in grounded_qs:
            for c in q.citations:
                citations.append(c.to_dict())

        return {
            "source_id": str(job.id),
            "title": job.title,
            "company": job.company,
            "seniority_level": job.seniority_level.value,
            "ingestion_status": parsed.get("rag", {}).get("status", IngestionStatus.INDEXED.value),
            "total_chunks": parsed.get("rag", {}).get("chunk_count", 0),
            "requirements_matrix": [r.to_dict() for r in req_objs],
            "candidate_match": match.to_dict(),
            "grounded_questions": [q.to_dict() for q in grounded_qs],
            "citations": citations,
            "targeted_preparation": [
                f"Prepare structured architectural trade-off diagrams for {job.company or 'target company'}'s core domain.",
                f"Review high-concurrency failure patterns (circuit breakers, dead letter queues, rate limiters).",
                f"Rehearse behavioral responses using the STAR method for technical leadership scenarios.",
            ],
            "disclaimer": (
                "Company-specific questions and requirements are grounded in your uploaded source documents. "
                "General questions indicate areas where source context was insufficient."
            ),
        }
