import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.db.types import ExperienceLevel
from app.services.rag.models import (
    ExplicitnessLevel,
    IngestionStatus,
    QuestionGroundingLevel,
    RequirementCategory,
    RetrievalConfidence,
    SourceType,
)


class SourceIngestRequest(BaseModel):
    """Request payload for ingesting a company document or job description."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=2, max_length=128, description="Title of the job or document")
    company: str | None = Field(None, max_length=128, description="Target company name")
    seniority_level: ExperienceLevel = Field(default=ExperienceLevel.MID, description="Seniority level")
    source_type: SourceType = Field(default=SourceType.JOB_DESCRIPTION, description="Type of source document")
    raw_text: str = Field(..., min_length=20, max_length=500_000, description="Raw text content to ingest")


class SourceIngestResponse(BaseModel):
    """Result of source ingestion and semantic indexing."""

    model_config = ConfigDict(from_attributes=True)

    source_id: str
    title: str
    company: str | None = None
    status: IngestionStatus
    message: str
    chunk_count: int
    requirements_count: int
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RAGSourceListItem(BaseModel):
    """Summary of an ingested context source for the current user."""

    model_config = ConfigDict(from_attributes=True)

    source_id: str
    title: str
    company: str | None = None
    seniority_level: str
    source_type: str
    status: str
    chunk_count: int
    requirements_count: int
    created_at: datetime


class SemanticSearchRequest(BaseModel):
    """Request payload for searching across ingested company context chunks."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=2, max_length=500, description="Search query")
    top_k: int = Field(default=4, ge=1, le=10, description="Number of chunks to return")
    min_relevance_threshold: float = Field(default=0.25, ge=0.0, le=1.0, description="Minimum cosine similarity")
    source_id: str | None = Field(default=None, description="Optional filter by specific source ID")


class SemanticSearchResponse(BaseModel):
    """Result of semantic chunk retrieval with verifiable citations."""

    query: str
    confidence: RetrievalConfidence
    summary: str
    citations: list[dict[str, Any]]


class GroundedQuestionItem(BaseModel):
    """Structured interview question grounded in company context with citation evidence."""

    question_id: str
    question: str
    question_type: str
    competency: str
    difficulty: str
    grounding_level: QuestionGroundingLevel
    rationale: str
    citations: list[dict[str, Any]]
    target_weakness: str | None = None


class GroundedQuestionsRequest(BaseModel):
    """Request payload for generating company-grounded interview questions."""

    model_config = ConfigDict(extra="forbid")

    role: str = Field(..., min_length=2, max_length=128)
    seniority: str = Field(default="Senior", max_length=64)
    difficulty: str = Field(default="Hard", max_length=64)
    source_id: str | None = Field(default=None, description="Source ID to ground against")
    count: int = Field(default=3, ge=1, le=10)


class GroundedQuestionsResponse(BaseModel):
    """List of generated questions with source provenance and grounding labels."""

    role: str
    source_id: str | None = None
    questions: list[GroundedQuestionItem]


class CompanyPreparationResponse(BaseModel):
    """Full company preparation package containing requirement matrix, match, questions, and citations."""

    source_id: str
    title: str
    company: str | None = None
    seniority_level: str
    ingestion_status: str
    total_chunks: int
    requirements_matrix: list[dict[str, Any]]
    candidate_match: dict[str, Any]
    grounded_questions: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    targeted_preparation: list[str]
    disclaimer: str
