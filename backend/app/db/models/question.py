import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID

if TYPE_CHECKING:
    from app.db.models.answer import Answer
    from app.db.models.coding_submission import CodingSubmission
    from app.db.models.evaluation import Evaluation
    from app.db.models.interview import Interview


class Question(Base, UUIDPrimaryKeyMixin):
    """Individual question generated or assigned for an interview session."""

    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint(
            "interview_id",
            "order_index",
            name="uq_questions_interview_order",
        ),
        Index("idx_questions_interview_order", "interview_id", "order_index"),
    )

    interview_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("interviews.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    order_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    topic: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    difficulty: Mapped[str] = mapped_column(
        String(32),
        default="medium",
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    context_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    ideal_answer_rubric: Mapped[str] = mapped_column(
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
        back_populates="questions",
    )
    answer: Mapped["Answer | None"] = relationship(
        "Answer",
        back_populates="question",
        uselist=False,
        cascade="all, delete-orphan",
    )
    evaluations: Mapped[list["Evaluation"]] = relationship(
        "Evaluation",
        back_populates="question",
        cascade="all, delete-orphan",
    )
    coding_submissions: Mapped[list["CodingSubmission"]] = relationship(
        "CodingSubmission",
        back_populates="question",
        cascade="all, delete-orphan",
    )
