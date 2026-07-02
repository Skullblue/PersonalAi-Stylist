from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.wardrobe_item import WardrobeItem


class WardrobeItemTag(Base):
    __tablename__ = "wardrobe_item_tags"

    item_id: Mapped[int] = mapped_column(
        ForeignKey("wardrobe_items.id", ondelete="CASCADE"), primary_key=True
    )
    tag: Mapped[str] = mapped_column(String(50), primary_key=True)

    item: Mapped[WardrobeItem] = relationship("WardrobeItem", back_populates="item_tags")
