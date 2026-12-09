import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID, JSON_VARIANT, CodingSubmissionStatus

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.question import Question


class CodingSubmission(Base, UUIDPrimaryKeyMixin):
    """Persistence model for coding question attempts and execution results."""

    __tablename__ = "coding_submissions"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("interviews.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("questions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    submitted_code: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    status: Mapped[CodingSubmissionStatus] = mapped_column(
        Enum(
            CodingSubmissionStatus,
            name="coding_submission_status_enum",
            native_enum=False,
        ),
        default=CodingSubmissionStatus.SUBMITTED,
        nullable=False,
    )
    execution_time_ms: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    memory_used_mb: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    test_cases_passed: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    total_test_cases: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    test_results: Mapped[dict[str, Any]] = mapped_column(
        JSON_VARIANT,
        default=dict,
        nullable=False,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # --- Relationships ---
    interview: Mapped["Interview"] = relationship(
        "Interview",
        back_populates="coding_submissions",
    )
    question: Mapped["Question"] = relationship(
        "Question",
        back_populates="coding_submissions",
    )
