import enum
import uuid
from typing import Any

from sqlalchemy import JSON, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.types import TypeDecorator

# Cross-dialect JSON type supporting PostgreSQL JSONB and standard JSON fallback
JSON_VARIANT = JSON().with_variant(JSONB, "postgresql")

# Cross-dialect UUID type supporting PostgreSQL native UUID and CHAR(36) fallback
UUID_VARIANT = Uuid(as_uuid=True).with_variant(PG_UUID(as_uuid=True), "postgresql")


class GUID(TypeDecorator):
    """Platform-independent GUID type that handles UUID natively in PostgreSQL and as CHAR(36) in others."""

    impl = Uuid(as_uuid=True)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(Uuid(as_uuid=True))

    def process_bind_param(self, value: Any, dialect):
        if value is None:
            return value
        elif isinstance(value, uuid.UUID):
            return value
        elif isinstance(value, str):
            return uuid.UUID(value)
        return value

    def process_result_value(self, value: Any, dialect):
        if value is None:
            return value
        elif isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(str(value))


# --- Database Enum Definitions (Aligned with Phase 0 Blueprint) ---


class UserRole(enum.StrEnum):
    """User account authorization role."""

    CANDIDATE = "candidate"
    INTERVIEWER = "interviewer"
    ADMIN = "admin"


class ExperienceLevel(enum.StrEnum):
    """Candidate target career seniority level."""

    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"


class SkillGapClassification(enum.StrEnum):
    """Four-tier skill gap categorization."""

    STRONG = "strong"
    MODERATE = "moderate"
    WEAK = "weak"
    MISSING = "missing"


class InterviewMode(enum.StrEnum):
    """Supported interview simulation mode."""

    TEXT = "text"
    CODING = "coding"
    VOICE = "voice"


class DifficultyLevel(enum.StrEnum):
    """Interview question difficulty tier."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    ADAPTIVE = "adaptive"


class InterviewStatus(enum.StrEnum):
    """Lifecycle status of an interview session."""

    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class RoadmapStatus(enum.StrEnum):
    """Status of a personalized study roadmap."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class RoadmapItemPriority(enum.StrEnum):
    """Priority level for roadmap milestones."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RoadmapItemStatus(enum.StrEnum):
    """Milestone completion state."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    MASTERED = "mastered"


class CodingSubmissionStatus(enum.StrEnum):
    """Execution status for coding challenge submissions."""

    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    WRONG_ANSWER = "wrong_answer"
    TIME_LIMIT_EXCEEDED = "time_limit_exceeded"
    MEMORY_LIMIT_EXCEEDED = "memory_limit_exceeded"
    RUNTIME_ERROR = "runtime_error"
