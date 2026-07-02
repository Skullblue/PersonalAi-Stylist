from __future__ import annotations

import enum
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, Enum, ForeignKey, SmallInteger, String
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.user import User
    from app.models.wardrobe_item_tag import WardrobeItemTag


class ConditionStatus(enum.StrEnum):
    CLEAN = "Clean"
    IN_LAUNDRY = "In Laundry"
    NEEDS_REPAIR = "Needs Repair"
    DONATED_REMOVED = "Donated/Removed"


class WardrobeItem(Base):
    __tablename__ = "wardrobe_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False
    )

    color: Mapped[str] = mapped_column(String(50), nullable=False)
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    season: Mapped[str] = mapped_column(
        Enum(
            "Spring",
            "Summer",
            "Autumn",
            "Winter",
            "All-Season",
            name="season_enum",
        ),
        nullable=False,
    )
    occasion: Mapped[str] = mapped_column(String(100), nullable=False)

    fabric: Mapped[str | None] = mapped_column(String(50), nullable=True)
    texture: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fit: Mapped[str | None] = mapped_column(String(50), nullable=True)
    brand: Mapped[str | None] = mapped_column(String(100), nullable=True)
    style: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pattern: Mapped[str | None] = mapped_column(String(50), nullable=True)
    condition_status: Mapped[ConditionStatus] = mapped_column(
        Enum(
            ConditionStatus,
            name="condition_status_enum",
            values_callable=lambda x: [e.value for e in x],
        ),
        default=ConditionStatus.CLEAN,
        nullable=False,
    )
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    favorite_level: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    material: Mapped[str | None] = mapped_column(String(50), nullable=True)
    tags: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    vision_data: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)

    user: Mapped[User] = relationship("User", back_populates="wardrobe_items")
    category: Mapped[Category] = relationship("Category")
    item_tags: Mapped[list[WardrobeItemTag]] = relationship(
        "WardrobeItemTag", back_populates="item", cascade="all, delete-orphan"
    )
