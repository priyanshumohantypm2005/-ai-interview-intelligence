import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.types import GUID, RoadmapStatus

if TYPE_CHECKING:
    from app.db.models.interview import Interview
    from app.db.models.roadmap_item import RoadmapItem
    from app.db.models.user import User


class Roadmap(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Personalized study and coaching roadmap synthesized for a candidate."""

    __tablename__ = "roadmaps"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_interview_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID,
        ForeignKey("interviews.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    target_role: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    status: Mapped[RoadmapStatus] = mapped_column(
        Enum(RoadmapStatus, name="roadmap_status_enum", native_enum=False),
        default=RoadmapStatus.ACTIVE,
        nullable=False,
    )

    # --- Relationships ---
    user: Mapped["User"] = relationship(
        "User",
        back_populates="roadmaps",
    )
    source_interview: Mapped["Interview | None"] = relationship(
        "Interview",
        back_populates="roadmaps",
    )
    items: Mapped[list["RoadmapItem"]] = relationship(
        "RoadmapItem",
        back_populates="roadmap",
        cascade="all, delete-orphan",
        order_by="RoadmapItem.sequence_order",
    )
