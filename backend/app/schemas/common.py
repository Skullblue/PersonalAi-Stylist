from __future__ import annotations

import enum
from datetime import datetime

from pydantic import BaseModel


class ConditionStatus(enum.StrEnum):
    CLEAN = "Clean"
    IN_LAUNDRY = "In Laundry"
    NEEDS_REPAIR = "Needs Repair"
    DONATED_REMOVED = "Donated/Removed"


class Season(enum.StrEnum):
    SPRING = "Spring"
    SUMMER = "Summer"
    AUTUMN = "Autumn"
    WINTER = "Winter"
    ALL_SEASON = "All-Season"


class CategoryResponse(BaseModel):
    id: int
    name: str
    parent_id: int | None = None
    is_active: bool = True

    model_config = {"from_attributes": True}


class ColorSynonymResponse(BaseModel):
    id: int
    canonical_color: str
    synonym: str

    model_config = {"from_attributes": True}


class PaginatedResponse[T](BaseModel):
    total: int
    page: int
    page_size: int
    items: list[T]


class TimestampMixin(BaseModel):
    created_at: datetime
    updated_at: datetime | None = None
