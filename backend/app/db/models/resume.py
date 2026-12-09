import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import GUID, JSON_VARIANT

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.skill_gap import SkillGap
    from app.db.models.user import User


class Resume(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Candidate uploaded resume file and structured extraction data."""

    __tablename__ = "resumes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    file_path: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
    )
    file_format: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
    )
    file_size_bytes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    parsed_data: Mapped[dict[str, Any]] = mapped_column(
        JSON_VARIANT,
        default=dict,
        nullable=False,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="resumes",
    )
    skill_gaps: Mapped[list["SkillGap"]] = relationship(
        "SkillGap",
        back_populates="resume",
        cascade="all, delete-orphan",
    )
    interviews: Mapped[list["Interview"]] = relationship(
        "Interview",
        back_populates="resume",
    )
