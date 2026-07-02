from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.feedback import Feedback
    from app.models.outfit_item import OutfitItem
    from app.models.user import User


class OutfitStatus(enum.StrEnum):
    SUGGESTED = "suggested"
    WORN = "worn"


class Outfit(Base):
    __tablename__ = "outfits"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    status: Mapped[OutfitStatus] = mapped_column(
        SAEnum(
            OutfitStatus,
            name="outfit_status_enum",
            values_callable=lambda x: [e.value for e in x],
        ),
        default=OutfitStatus.SUGGESTED,
        nullable=False,
    )
    score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    weather_snapshot: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    reasoning_snapshot: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    confirmed_worn_at: Mapped[datetime | None] = mapped_column(nullable=True)

    user: Mapped[User] = relationship("User", back_populates="outfits")
    items: Mapped[list[OutfitItem]] = relationship(
        "OutfitItem", back_populates="outfit", cascade="all, delete-orphan"
    )
    feedback_entries: Mapped[list[Feedback]] = relationship(
        "Feedback", back_populates="outfit", cascade="all, delete-orphan"
    )
