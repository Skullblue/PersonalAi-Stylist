from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from app.schemas.wardrobe import WardrobeItemResponse


class GenerateRequest(BaseModel):
    season: str | None = None
    occasion: str | None = None
    count: int = 5


class ScoredItem(BaseModel):
    item: WardrobeItemResponse
    score: float
    breakdown: dict[str, float]


class ScoredOutfit(BaseModel):
    items: list[WardrobeItemResponse]
    score: float
    breakdown: dict[str, float]


class GenerateResponse(BaseModel):
    outfits: list[ScoredOutfit]
    context: dict[str, str] = {}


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


class OutfitItemCounts(BaseModel):
    total: int
    suggested: int
    worn: int
