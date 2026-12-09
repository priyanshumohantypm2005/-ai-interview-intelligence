import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import (
    GUID,
    DifficultyLevel,
    InterviewMode,
    InterviewStatus,
)

if TYPE_CHECKING:
    from app.db.models.coding_submission import CodingSubmission
    from app.db.models.evaluation import Evaluation
    from app.db.models.job import Job
    from app.db.models.question import Question
    from app.db.models.resume import Resume
    from app.db.models.roadmap import Roadmap
    from app.db.models.user import User


class Interview(Base, UUIDPrimaryKeyMixin):
    """Interview session orchestrating an individual mock interview."""

    __tablename__ = "interviews"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID,
        ForeignKey("jobs.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    resume_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID,
        ForeignKey("resumes.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    interview_mode: Mapped[InterviewMode] = mapped_column(
        Enum(InterviewMode, name="interview_mode_enum", native_enum=False),
        default=InterviewMode.TEXT,
        nullable=False,
    )
    difficulty_level: Mapped[DifficultyLevel] = mapped_column(
        Enum(DifficultyLevel, name="difficulty_level_enum", native_enum=False),
        default=DifficultyLevel.MEDIUM,
        nullable=False,
    )
    status: Mapped[InterviewStatus] = mapped_column(
        Enum(InterviewStatus, name="interview_status_enum", native_enum=False),
        default=InterviewStatus.CREATED,
        nullable=False,
    )
    overall_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    total_duration_seconds: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="interviews",
    )
    job: Mapped["Job | None"] = relationship(
        "Job",
        back_populates="interviews",
    )
    resume: Mapped["Resume | None"] = relationship(
        "Resume",
        back_populates="interviews",
    )
    questions: Mapped[list["Question"]] = relationship(
        "Question",
        back_populates="interview",
        cascade="all, delete-orphan",
        order_by="Question.order_index",
    )
    evaluations: Mapped[list["Evaluation"]] = relationship(
        "Evaluation",
        back_populates="interview",
        cascade="all, delete-orphan",
    )
    coding_submissions: Mapped[list["CodingSubmission"]] = relationship(
        "CodingSubmission",
        back_populates="interview",
        cascade="all, delete-orphan",
    )
    roadmaps: Mapped[list["Roadmap"]] = relationship(
        "Roadmap",
        back_populates="source_interview",
    )
