from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.chat_history import ChatHistory
    from app.models.outfit import Outfit
    from app.models.password_reset_token import PasswordResetToken
    from app.models.preference_weight import PreferenceWeight
    from app.models.user_profile import UserProfile
    from app.models.user_settings import UserSettings
    from app.models.wardrobe_item import WardrobeItem


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.now, onupdate=datetime.now)

    profile: Mapped[UserProfile | None] = relationship(
        "UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    settings: Mapped[UserSettings | None] = relationship(
        "UserSettings", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    wardrobe_items: Mapped[list[WardrobeItem]] = relationship(
        "WardrobeItem", back_populates="user", cascade="all, delete-orphan"
    )
    outfits: Mapped[list[Outfit]] = relationship(
        "Outfit", back_populates="user", cascade="all, delete-orphan"
    )
    preference_weights: Mapped[list[PreferenceWeight]] = relationship(
        "PreferenceWeight", back_populates="user", cascade="all, delete-orphan"
    )
    chat_messages: Mapped[list[ChatHistory]] = relationship(
        "ChatHistory", back_populates="user", cascade="all, delete-orphan"
    )
    password_reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        "PasswordResetToken", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User {self.id}: {self.email}>"
