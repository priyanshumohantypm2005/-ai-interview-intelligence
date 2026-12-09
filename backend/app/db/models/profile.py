import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import GUID, ExperienceLevel

if TYPE_CHECKING:
    from app.db.models.candidate_skill import CandidateSkill
    from app.db.models.user import User


class Profile(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Candidate biographical and career metadata."""

    __tablename__ = "profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    full_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    phone: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )
    target_role: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    experience_level: Mapped[ExperienceLevel] = mapped_column(
        Enum(ExperienceLevel, name="experience_level_enum", native_enum=False),
        default=ExperienceLevel.ENTRY,
        nullable=False,
    )
    github_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    linkedin_url: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="profile",
    )
    candidate_skills: Mapped[list["CandidateSkill"]] = relationship(
        "CandidateSkill",
        back_populates="profile",
        cascade="all, delete-orphan",
    )
