from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, model_validator

from app.schemas.wardrobe import WardrobeItemResponse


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
    items: list[WardrobeItemResponse] = []

    model_config = {"from_attributes": True}

    @model_validator(mode="before")
    @classmethod
    def extract_outfit_items(cls, data: object) -> object:
        if not hasattr(data, "items"):
            return data
        wardrobe_items = []
        for oi in data.items:
            if hasattr(oi, "item") and oi.item is not None:
                wardrobe_items.append(WardrobeItemResponse.model_validate(oi.item))
        result = {c.name: getattr(data, c.name) for c in data.__table__.columns}  # type: ignore[attr-defined]
        result["items"] = wardrobe_items
        return result


class OutfitUpdate(BaseModel):
    status: str | None = None
    score: float | None = None
    confirmed_worn_at: datetime | None = None
