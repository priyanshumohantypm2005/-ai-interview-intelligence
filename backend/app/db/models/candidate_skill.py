import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID

if TYPE_CHECKING:
    from app.db.models.profile import Profile
    from app.db.models.skill import Skill


class CandidateSkill(Base, UUIDPrimaryKeyMixin):
    """Candidate proficiency in a canonical technical skill."""

    __tablename__ = "candidate_skills"
    __table_args__ = (
        UniqueConstraint("profile_id", "skill_id", name="uq_candidate_skills_profile_skill"),
    )

    profile_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("profiles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("skills.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    proficiency_level: Mapped[str] = mapped_column(
        String(32),
        default="intermediate",
        nullable=False,
    )
    years_experience: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    evidence_source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # --- Relationships ---
    profile: Mapped["Profile"] = relationship(
        "Profile",
        back_populates="candidate_skills",
    )
    skill: Mapped["Skill"] = relationship(
        "Skill",
        back_populates="candidate_skills",
    )
