from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ProfileUpdate(BaseModel):
    preferred_fits: list[str] | None = None
    colors_to_avoid: list[str] | None = None
    style_preferences: dict[str, object] | None = None
    budget_preference: str | None = None
    favorite_brands: list[str] | None = None
    lifestyle: str | None = None
    profession: str | None = None
    weather_preference: str | None = None
    confidence_level: int | None = None
    fashion_goals: list[str] | None = None


class ProfileResponse(BaseModel):
    user_id: int
    preferred_fits: list[str] | None = None
    colors_to_avoid: list[str] | None = None
    style_preferences: dict[str, object] | None = None
    budget_preference: str | None = None
    favorite_brands: list[str] | None = None
    lifestyle: str | None = None
    profession: str | None = None
    weather_preference: str | None = None
    confidence_level: int | None = None
    fashion_goals: list[str] | None = None
    profile_completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}
