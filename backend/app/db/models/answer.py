import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID

if TYPE_CHECKING:
    from app.db.models.question import Question


class Answer(Base, UUIDPrimaryKeyMixin):
    """Candidate response submitted for a specific interview question."""

    __tablename__ = "answers"

    question_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("questions.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    candidate_answer: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    audio_recording_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )
    audio_transcript: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    duration_seconds: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # --- Relationships ---
    question: Mapped["Question"] = relationship(
        "Question",
        back_populates="answer",
    )
