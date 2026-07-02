from __future__ import annotations

from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ColorSynonym(Base):
    __tablename__ = "color_synonyms"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    canonical_color: Mapped[str] = mapped_column(String(50), nullable=False)
    synonym: Mapped[str] = mapped_column(String(50), nullable=False)

    __table_args__ = (UniqueConstraint("canonical_color", "synonym", name="uq_color_synonym"),)
