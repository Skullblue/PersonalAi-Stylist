from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class OutfitItemResponse(BaseModel):
    outfit_id: int
    item_id: int

    model_config = {"from_attributes": True}


class OutfitResponse(BaseModel):
    id: int
    user_id: int
    status: str = "suggested"
    score: float | None = None
    weather_snapshot: dict[str, object] | None = None
    reasoning_snapshot: dict[str, object] | None = None
    created_at: datetime
    confirmed_worn_at: datetime | None = None

    model_config = {"from_attributes": True}
