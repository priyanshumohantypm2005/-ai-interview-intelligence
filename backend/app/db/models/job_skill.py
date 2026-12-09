import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID

if TYPE_CHECKING:
    from app.db.models.job import Job
    from app.db.models.skill import Skill


class JobSkill(Base, UUIDPrimaryKeyMixin):
    """Job role requirement for a technical skill (required vs preferred)."""

    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_id", "skill_id", name="uq_job_skills_job_skill"),)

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
    requirement_type: Mapped[str] = mapped_column(
        String(32),
        default="required",
        nullable=False,
    )
    min_years_experience: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # --- Relationships ---
    job: Mapped["Job"] = relationship(
        "Job",
        back_populates="job_skills",
    )
    skill: Mapped["Skill"] = relationship(
        "Skill",
        back_populates="job_skills",
    )
