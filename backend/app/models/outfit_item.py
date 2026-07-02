from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.outfit import Outfit
    from app.models.wardrobe_item import WardrobeItem


class OutfitItem(Base):
    __tablename__ = "outfit_items"

    outfit_id: Mapped[int] = mapped_column(
        ForeignKey("outfits.id", ondelete="CASCADE"), primary_key=True
    )
    item_id: Mapped[int] = mapped_column(
        ForeignKey("wardrobe_items.id", ondelete="RESTRICT"), primary_key=True
    )

    outfit: Mapped[Outfit] = relationship("Outfit", back_populates="items")
    item: Mapped[WardrobeItem] = relationship("WardrobeItem")
