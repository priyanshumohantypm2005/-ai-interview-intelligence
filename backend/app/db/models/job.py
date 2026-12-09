import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import GUID, JSON_VARIANT, ExperienceLevel

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.job_skill import JobSkill
    from app.db.models.skill_gap import SkillGap
    from app.db.models.user import User


class Job(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Target job description and extracted role requirements."""

    __tablename__ = "jobs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    company: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    seniority_level: Mapped[ExperienceLevel] = mapped_column(
        Enum(ExperienceLevel, name="job_seniority_enum", native_enum=False),
        default=ExperienceLevel.MID,
        nullable=False,
    )
    raw_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    parsed_requirements: Mapped[dict[str, Any]] = mapped_column(
        JSON_VARIANT,
        default=dict,
        nullable=False,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="jobs",
    )
    job_skills: Mapped[list["JobSkill"]] = relationship(
        "JobSkill",
        back_populates="job",
        cascade="all, delete-orphan",
    )
    skill_gaps: Mapped[list["SkillGap"]] = relationship(
        "SkillGap",
        back_populates="job",
        cascade="all, delete-orphan",
    )
    interviews: Mapped[list["Interview"]] = relationship(
        "Interview",
        back_populates="job",
    )
