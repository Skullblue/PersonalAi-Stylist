from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.auth.dependencies import CurrentUser
from app.config import settings
from app.dependencies import SessionDep
from app.models.category import Category
from app.models.wardrobe_item import WardrobeItem
from app.models.wardrobe_item_tag import WardrobeItemTag
from app.schemas.common import CategoryResponse, PaginatedResponse
from app.schemas.wardrobe import (
    WardrobeItemCreate,
    WardrobeItemResponse,
    WardrobeItemUpdate,
)
from app.vision.pipeline import analyze_image

_ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
_MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB

router = APIRouter(prefix="/wardrobe", tags=["wardrobe"])


def _generate_image_path(user_id: int) -> str:
    return f"/wardrobe_images/user_{user_id}/{uuid.uuid4().hex}.jpg"


def _apply_filters(query, current_user_id: int, **filters) -> tuple:
    query = query.where(WardrobeItem.user_id == current_user_id)

    if filters.get("season") is not None:
        query = query.where(WardrobeItem.season == filters["season"])
    if filters.get("occasion") is not None:
        query = query.where(WardrobeItem.occasion.ilike(f"%{filters['occasion']}%"))
    if filters.get("category_id") is not None:
        query = query.where(WardrobeItem.category_id == filters["category_id"])
    if filters.get("color") is not None:
        query = query.where(WardrobeItem.color.ilike(f"%{filters['color']}%"))
    if filters.get("is_active") is not None:
        query = query.where(WardrobeItem.is_active == filters["is_active"])
    if filters.get("search") is not None:
        search = filters["search"]
        query = query.where(
            WardrobeItem.brand.ilike(f"%{search}%")
            | WardrobeItem.occasion.ilike(f"%{search}%")
            | WardrobeItem.color.ilike(f"%{search}%")
        )
    return query


@router.post("", response_model=WardrobeItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    body: WardrobeItemCreate,
    session: SessionDep,
    current_user: CurrentUser,
) -> WardrobeItemResponse:
    item = WardrobeItem(
        user_id=current_user.id,
        category_id=body.category_id,
        color=body.color,
        image_path=_generate_image_path(current_user.id),
        season=body.season.value,
        occasion=body.occasion,
        fabric=body.fabric,
        texture=body.texture,
        fit=body.fit,
        brand=body.brand,
        style=body.style,
        pattern=body.pattern,
        condition_status=body.condition_status,
        purchase_date=body.purchase_date,
        favorite_level=body.favorite_level,
        material=body.material,
    )
    session.add(item)
    await session.flush()

    if body.tags:
        for tag in body.tags:
            session.add(WardrobeItemTag(item_id=item.id, tag=tag))
        await session.flush()

    result = await session.execute(
        select(WardrobeItem)
        .where(WardrobeItem.id == item.id)
        .options(selectinload(WardrobeItem.item_tags))
    )
    item = result.scalar_one()
    return WardrobeItemResponse.model_validate(item)


@router.get("", response_model=PaginatedResponse[WardrobeItemResponse])
async def list_items(
    session: SessionDep,
    current_user: CurrentUser,
    page: int = 1,
    page_size: int = 20,
    season: str | None = None,
    occasion: str | None = None,
    category_id: int | None = None,
    color: str | None = None,
    search: str | None = None,
    is_active: bool | None = None,
) -> PaginatedResponse[WardrobeItemResponse]:
    base = select(WardrobeItem.user_id)

    filters = {
        "season": season,
        "occasion": occasion,
        "category_id": category_id,
        "color": color,
        "search": search,
        "is_active": is_active,
    }

    count_filtered = _apply_filters(base, current_user.id, **filters)
    count_query = select(func.count()).select_from(count_filtered.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    data_query = _apply_filters(
        select(WardrobeItem).options(selectinload(WardrobeItem.item_tags)),
        current_user.id,
        **filters,
    )
    data_query = data_query.order_by(WardrobeItem.created_at.desc())
    data_query = data_query.offset((page - 1) * page_size).limit(page_size)

    result = await session.execute(data_query)
    items = result.scalars().all()

    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[WardrobeItemResponse.model_validate(i) for i in items],
    )


@router.get("/{item_id}", response_model=WardrobeItemResponse)
async def get_item(
    item_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> WardrobeItemResponse:
    query = (
        select(WardrobeItem)
        .where(
            WardrobeItem.id == item_id,
            WardrobeItem.user_id == current_user.id,
        )
        .options(selectinload(WardrobeItem.item_tags))
    )
    result = await session.execute(query)
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return WardrobeItemResponse.model_validate(item)


@router.patch("/{item_id}", response_model=WardrobeItemResponse)
async def update_item(
    item_id: int,
    body: WardrobeItemUpdate,
    session: SessionDep,
    current_user: CurrentUser,
) -> WardrobeItemResponse:
    query = (
        select(WardrobeItem)
        .where(
            WardrobeItem.id == item_id,
            WardrobeItem.user_id == current_user.id,
        )
        .options(selectinload(WardrobeItem.item_tags))
    )
    result = await session.execute(query)
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")

    update_data = body.model_dump(exclude_unset=True, exclude={"tags"})
    for field, value in update_data.items():
        if value is not None:
            setattr(item, field, value)

    if body.tags is not None:
        for tag_obj in item.item_tags:
            await session.delete(tag_obj)
        item.item_tags.clear()
        for tag in body.tags:
            new_tag = WardrobeItemTag(item_id=item.id, tag=tag)
            session.add(new_tag)
            item.item_tags.append(new_tag)

    await session.flush()
    result = await session.execute(
        select(WardrobeItem)
        .where(WardrobeItem.id == item.id)
        .options(selectinload(WardrobeItem.item_tags))
    )
    item = result.scalar_one()
    return WardrobeItemResponse.model_validate(item)


@router.post("/{item_id}/image", response_model=WardrobeItemResponse)
async def upload_item_image(
    item_id: int,
    file: UploadFile = File(...),  # noqa: B008
    session: SessionDep = None,
    current_user: CurrentUser = None,
) -> WardrobeItemResponse:
    if file.content_type not in _ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.content_type}. "
            f"Allowed: {', '.join(sorted(_ALLOWED_IMAGE_TYPES))}",
        )
    contents = await file.read()
    if len(contents) > _MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large ({len(contents)} bytes). Max: {_MAX_IMAGE_SIZE} bytes",
        )

    query = (
        select(WardrobeItem)
        .where(
            WardrobeItem.id == item_id,
            WardrobeItem.user_id == current_user.id,
        )
        .options(selectinload(WardrobeItem.item_tags))
    )
    result = await session.execute(query)
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")

    ext = Path(file.filename).suffix if file.filename else ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    relative_dir = f"user_{current_user.id}"
    relative_path = f"{relative_dir}/{filename}"

    upload_path = Path(settings.upload_dir) / relative_dir
    upload_path.mkdir(parents=True, exist_ok=True)
    file_path = upload_path / filename
    file_path.write_bytes(contents)

    item.image_path = f"/wardrobe_images/{relative_path}"
    try:
        vision_result = analyze_image(file_path)
        item.vision_data = vision_result
    except Exception:
        item.vision_data = None
    await session.flush()
    result = await session.execute(
        select(WardrobeItem)
        .where(WardrobeItem.id == item.id)
        .options(selectinload(WardrobeItem.item_tags))
    )
    item = result.scalar_one()
    return WardrobeItemResponse.model_validate(item)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> None:
    query = select(WardrobeItem).where(
        WardrobeItem.id == item_id,
        WardrobeItem.user_id == current_user.id,
    )
    result = await session.execute(query)
    item = result.scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    item.is_active = False
    await session.flush()
    return None


@router.get("/categories", response_model=list[CategoryResponse])
async def list_categories(
    session: SessionDep,
) -> list[CategoryResponse]:
    result = await session.execute(
        select(Category).where(Category.is_active).order_by(Category.name)
    )
    cats = result.scalars().all()
    return [CategoryResponse.model_validate(c) for c in cats]
