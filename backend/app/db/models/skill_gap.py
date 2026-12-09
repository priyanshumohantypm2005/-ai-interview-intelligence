import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID, JSON_VARIANT, SkillGapClassification

if TYPE_CHECKING:
    from app.db.models.job import Job
    from app.db.models.resume import Resume
    from app.db.models.skill import Skill
    from app.db.models.user import User


class SkillGap(Base, UUIDPrimaryKeyMixin):
    """Result of comparing candidate capabilities against a specific target job."""

    __tablename__ = "skill_gaps"
    __table_args__ = (Index("idx_skill_gaps_lookup", "user_id", "resume_id", "job_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("resumes.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("jobs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    classification: Mapped[SkillGapClassification] = mapped_column(
        Enum(
            SkillGapClassification,
            name="skill_gap_classification_enum",
            native_enum=False,
        ),
        nullable=False,
    )
    match_confidence: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )
    rationale: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    evidence_excerpts: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="skill_gaps",
    )
    resume: Mapped["Resume"] = relationship(
        "Resume",
        back_populates="skill_gaps",
    )
    job: Mapped["Job"] = relationship(
        "Job",
        back_populates="skill_gaps",
    )
    skill: Mapped["Skill"] = relationship(
        "Skill",
        back_populates="skill_gaps",
    )
