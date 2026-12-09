from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import JSON_VARIANT

if TYPE_CHECKING:
    from app.db.models.candidate_skill import CandidateSkill
    from app.db.models.job_skill import JobSkill
    from app.db.models.skill_gap import SkillGap


class Skill(Base, UUIDPrimaryKeyMixin):
    """Canonical master technical skill taxonomy."""

    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(64),
        default="general",
        nullable=False,
    )
    aliases: Mapped[list[str]] = mapped_column(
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
    candidate_skills: Mapped[list["CandidateSkill"]] = relationship(
        "CandidateSkill",
        back_populates="skill",
    )
    job_skills: Mapped[list["JobSkill"]] = relationship(
        "JobSkill",
        back_populates="skill",
    )
    skill_gaps: Mapped[list["SkillGap"]] = relationship(
        "SkillGap",
        back_populates="skill",
    )
