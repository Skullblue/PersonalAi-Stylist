from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, LargeBinary
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class UserProfile(Base):
    __tablename__ = "user_profile"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )

    height_cm_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    weight_kg_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    body_shape_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    skin_tone_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)

    preferred_fits: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    colors_to_avoid: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    shoulder_cm_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    waist_cm_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    chest_cm_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    hair_color_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    eye_color_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    face_shape_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    age_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    gender_enc: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)

    style_preferences: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    budget_preference: Mapped[str | None] = mapped_column(nullable=True)
    favorite_brands: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    lifestyle: Mapped[str | None] = mapped_column(nullable=True)
    profession: Mapped[str | None] = mapped_column(nullable=True)
    weather_preference: Mapped[str | None] = mapped_column(nullable=True)
    confidence_level: Mapped[int | None] = mapped_column(nullable=True)
    fashion_goals: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    profile_completed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)

    user: Mapped[User] = relationship("User", back_populates="profile")
