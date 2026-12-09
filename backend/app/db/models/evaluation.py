import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID, JSON_VARIANT

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.question import Question


class Evaluation(Base, UUIDPrimaryKeyMixin):
    """Structured multi-dimensional evaluation and qualitative feedback."""

    __tablename__ = "evaluations"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("interviews.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID,
        ForeignKey("questions.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    correctness_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    depth_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    relevance_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    problem_solving_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    communication_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    final_weighted_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    feedback_summary: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    strengths: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    weaknesses: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    missing_points: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    model_answer: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # --- Relationships ---
    interview: Mapped["Interview"] = relationship(
        "Interview",
        back_populates="evaluations",
    )
    question: Mapped["Question | None"] = relationship(
        "Question",
        back_populates="evaluations",
    )
