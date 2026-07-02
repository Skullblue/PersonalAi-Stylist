from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, field_validator


class FeedbackCreate(BaseModel):
    outfit_id: int
    type: str
    value: str

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v not in ("explicit", "implicit"):
            raise ValueError('type must be "explicit" or "implicit"')
        return v


class FeedbackResponse(BaseModel):
    id: int
    user_id: int
    outfit_id: int
    type: str
    value: str
    created_at: datetime

    model_config = {"from_attributes": True}
