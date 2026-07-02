from __future__ import annotations

from pydantic import BaseModel, Field


class SettingsUpdate(BaseModel):
    repeat_avoidance_days: int | None = Field(default=None, ge=0, le=365)
    weight_learning_threshold: int | None = Field(default=None, ge=1, le=100)
    weight_learning_window_days: int | None = Field(default=None, ge=1, le=365)


class SettingsResponse(BaseModel):
    user_id: int
    repeat_avoidance_days: int = 5
    weight_learning_threshold: int = 3
    weight_learning_window_days: int = 30

    model_config = {"from_attributes": True}
