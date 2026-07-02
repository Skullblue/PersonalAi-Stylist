from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.outfit import Outfit
    from app.models.user import User


class FeedbackType(enum.StrEnum):
    EXPLICIT = "explicit"
    IMPLICIT = "implicit"


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    outfit_id: Mapped[int] = mapped_column(
        ForeignKey("outfits.id", ondelete="CASCADE"), nullable=False
    )

    type: Mapped[FeedbackType] = mapped_column(
        SAEnum(
            FeedbackType,
            name="feedback_type_enum",
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
    )
    value: Mapped[str] = mapped_column(String(50), nullable=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    user: Mapped[User] = relationship("User")
    outfit: Mapped[Outfit] = relationship("Outfit", back_populates="feedback_entries")
