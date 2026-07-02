from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class WeightSource(enum.StrEnum):
    AUTO = "auto"
    MANUAL = "manual"


class PreferenceWeight(Base):
    __tablename__ = "preference_weights"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    factor_name: Mapped[str] = mapped_column(String(50), nullable=False)
    weight_value: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    source: Mapped[WeightSource] = mapped_column(
        SAEnum(
            WeightSource,
            name="weight_source_enum",
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    user: Mapped[User] = relationship("User", back_populates="preference_weights")
