import enum
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


class SourceType(str, enum.Enum):
    """Classification of ingested company/job context sources."""

    JOB_DESCRIPTION = "JOB_DESCRIPTION"
    COMPANY_DOC = "COMPANY_DOC"
    INTERVIEW_NOTES = "INTERVIEW_NOTES"


class IngestionStatus(str, enum.Enum):
    """Status of source document processing and indexing."""

    INDEXED = "INDEXED"
    INSUFFICIENT_CONTENT = "INSUFFICIENT_CONTENT"
    DUPLICATE = "DUPLICATE"
    FAILED = "FAILED"


class RequirementCategory(str, enum.Enum):
    """Categorization of role requirements aligned with platform competency dimensions."""

    TECHNICAL = "TECHNICAL"
    ARCHITECTURE = "ARCHITECTURE"
    ALGORITHMS = "ALGORITHMS"
    DEBUGGING = "DEBUGGING"
    COMMUNICATION = "COMMUNICATION"
    BEHAVIORAL = "BEHAVIORAL"
    LEADERSHIP = "LEADERSHIP"
    DOMAIN = "DOMAIN"


class ExplicitnessLevel(str, enum.Enum):
    """Whether requirement was explicitly written in source, inferred, or unknown."""

    EXPLICITLY_STATED = "EXPLICITLY_STATED"
    INFERRED = "INFERRED"
    UNKNOWN = "UNKNOWN"


class QuestionGroundingLevel(str, enum.Enum):
    """Verifiability and source grounding of generated interview questions."""

    DIRECTLY_GROUNDED = "DIRECTLY_GROUNDED"
    INFERRED_FROM_SOURCES = "INFERRED_FROM_SOURCES"
    GENERAL = "GENERAL"


class RetrievalConfidence(str, enum.Enum):
    """Confidence in retrieved source chunks based on similarity scores and count."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INSUFFICIENT_CONTEXT = "INSUFFICIENT_CONTEXT"


@dataclass
class DocumentChunk:
    """A deterministic, semantic segment of an ingested source document."""

    chunk_id: str
    source_id: str
    source_title: str
    company: str | None
    source_type: SourceType
    section_header: str
    order_index: int
    text: str
    char_start: int
    char_end: int
    embedding: list[float] = field(default_factory=list)
    has_injection_risk: bool = False
    injection_risk_tags: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "source_id": self.source_id,
            "source_title": self.source_title,
            "company": self.company,
            "source_type": self.source_type.value,
            "section_header": self.section_header,
            "order_index": self.order_index,
            "text": self.text,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "embedding": self.embedding,
            "has_injection_risk": self.has_injection_risk,
            "injection_risk_tags": self.injection_risk_tags,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocumentChunk":
        return cls(
            chunk_id=data["chunk_id"],
            source_id=data["source_id"],
            source_title=data.get("source_title", "Document"),
            company=data.get("company"),
            source_type=SourceType(data.get("source_type", SourceType.JOB_DESCRIPTION.value)),
            section_header=data.get("section_header", "General"),
            order_index=data.get("order_index", 1),
            text=data["text"],
            char_start=data.get("char_start", 0),
            char_end=data.get("char_end", len(data["text"])),
            embedding=data.get("embedding", []),
            has_injection_risk=data.get("has_injection_risk", False),
            injection_risk_tags=data.get("injection_risk_tags", []),
            created_at=data.get("created_at", datetime.now(timezone.utc).isoformat()),
        )


@dataclass
class SourceCitation:
    """Verifiable reference to a retrieved chunk supporting an answer or question."""

    citation_id: str
    source_id: str
    source_title: str
    section: str
    excerpt: str
    relevance_score: float
    source_type: SourceType = SourceType.JOB_DESCRIPTION

    def to_dict(self) -> dict[str, Any]:
        return {
            "citation_id": self.citation_id,
            "source_id": self.source_id,
            "source_title": self.source_title,
            "section": self.section,
            "excerpt": self.excerpt,
            "relevance_score": round(self.relevance_score, 3),
            "source_type": self.source_type.value,
        }


@dataclass
class JobRequirement:
    """A discrete requirement extracted from a job description."""

    requirement: str
    category: RequirementCategory
    importance: str  # "HIGH", "MEDIUM", "LOW"
    explicitness: ExplicitnessLevel
    evidence_excerpt: str | None = None
    confidence: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "requirement": self.requirement,
            "category": self.category.value,
            "importance": self.importance,
            "explicitness": self.explicitness.value,
            "evidence_excerpt": self.evidence_excerpt,
            "confidence": round(self.confidence, 2),
        }


@dataclass
class CandidateJobMatch:
    """Personalized match between candidate history and job requirements."""

    match_percentage: float
    demonstrated_strengths: list[dict[str, Any]]
    skill_gaps: list[dict[str, Any]]
    untested_requirements: list[dict[str, Any]]
    summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "match_percentage": round(self.match_percentage, 1),
            "demonstrated_strengths": self.demonstrated_strengths,
            "skill_gaps": self.skill_gaps,
            "untested_requirements": self.untested_requirements,
            "summary": self.summary,
        }


@dataclass
class GroundedQuestion:
    """An interview question grounded in company/job sources with citation evidence."""

    question_id: str
    question: str
    question_type: str
    competency: str
    difficulty: str
    grounding_level: QuestionGroundingLevel
    rationale: str
    citations: list[SourceCitation]
    target_weakness: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "question_id": self.question_id,
            "question": self.question,
            "question_type": self.question_type,
            "competency": self.competency,
            "difficulty": self.difficulty,
            "grounding_level": self.grounding_level.value,
            "rationale": self.rationale,
            "citations": [c.to_dict() for c in self.citations],
            "target_weakness": self.target_weakness,
        }
