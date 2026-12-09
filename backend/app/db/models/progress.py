import uuid
from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, Float, ForeignKey, Index, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import GUID, JSON_VARIANT

if TYPE_CHECKING:
    from app.db.models.user import User


class Progress(Base, UUIDPrimaryKeyMixin):
    """Longitudinal snapshot of candidate readiness, skill trends, and score history."""

    __tablename__ = "progress"
    __table_args__ = (Index("idx_progress_user_recorded_date", "user_id", "recorded_date"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    recorded_date: Mapped[date] = mapped_column(
        Date,
        server_default=func.current_date(),
        nullable=False,
    )
    cumulative_readiness_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    avg_technical_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    avg_communication_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    avg_problem_solving_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )
    top_weaknesses: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    top_strengths: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    category_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSON_VARIANT,
        default=dict,
        nullable=False,
    )
    total_interviews_completed: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="progress_records",
    )
