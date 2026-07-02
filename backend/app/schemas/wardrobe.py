from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, model_validator

from app.schemas.common import ConditionStatus, Season


class WardrobeItemCreate(BaseModel):
    category_id: int
    color: str
    season: Season
    occasion: str
    fabric: str | None = None
    texture: str | None = None
    fit: str | None = None
    brand: str | None = None
    style: str | None = None
    pattern: str | None = None
    condition_status: ConditionStatus = ConditionStatus.CLEAN
    purchase_date: date | None = None
    favorite_level: int | None = None
    material: str | None = None
    tags: list[str] | None = None


class WardrobeItemUpdate(BaseModel):
    category_id: int | None = None
    color: str | None = None
    season: Season | None = None
    occasion: str | None = None
    fabric: str | None = None
    texture: str | None = None
    fit: str | None = None
    brand: str | None = None
    style: str | None = None
    pattern: str | None = None
    condition_status: ConditionStatus | None = None
    purchase_date: date | None = None
    favorite_level: int | None = None
    material: str | None = None
    tags: list[str] | None = None
    is_active: bool | None = None
    image_path: str | None = None


class WardrobeItemResponse(BaseModel):
    id: int
    user_id: int
    category_id: int
    color: str
    image_path: str
    season: str
    occasion: str
    fabric: str | None = None
    texture: str | None = None
    fit: str | None = None
    brand: str | None = None
    style: str | None = None
    pattern: str | None = None
    condition_status: str = "Clean"
    purchase_date: date | None = None
    favorite_level: int | None = None
    material: str | None = None
    tags: list[str] = []
    vision_data: dict[str, object] | None = None
    is_active: bool = True
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}

    @model_validator(mode="before")
    @classmethod
    def extract_item_tags(cls, data: object) -> object:
        if not hasattr(data, "item_tags"):
            return data
        result = {c.name: getattr(data, c.name) for c in data.__table__.columns}
        result["tags"] = [t.tag for t in data.item_tags]
        return result
