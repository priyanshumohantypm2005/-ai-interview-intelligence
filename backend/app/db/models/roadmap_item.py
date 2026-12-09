import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin
from app.db.types import (
    GUID,
    JSON_VARIANT,
    RoadmapItemPriority,
    RoadmapItemStatus,
)

if TYPE_CHECKING:
    from app.db.models.roadmap import Roadmap


class RoadmapItem(Base, UUIDPrimaryKeyMixin):
    """Individual study milestone or preparation task in a candidate roadmap."""

    __tablename__ = "roadmap_items"
    __table_args__ = (
        UniqueConstraint(
            "roadmap_id",
            "sequence_order",
            name="uq_roadmap_items_roadmap_sequence",
        ),
    )

    roadmap_id: Mapped[uuid.UUID] = mapped_column(
        GUID,
        ForeignKey("roadmaps.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    sequence_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    topic: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    skill_category: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    priority: Mapped[RoadmapItemPriority] = mapped_column(
        Enum(
            RoadmapItemPriority,
            name="roadmap_item_priority_enum",
            native_enum=False,
        ),
        default=RoadmapItemPriority.MEDIUM,
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    learning_resources: Mapped[list[Any]] = mapped_column(
        JSON_VARIANT,
        default=list,
        nullable=False,
    )
    practice_prompt: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    status: Mapped[RoadmapItemStatus] = mapped_column(
        Enum(
            RoadmapItemStatus,
            name="roadmap_item_status_enum",
            native_enum=False,
        ),
        default=RoadmapItemStatus.PENDING,
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # --- Relationships ---
    roadmap: Mapped["Roadmap"] = relationship(
        "Roadmap",
        back_populates="items",
    )
