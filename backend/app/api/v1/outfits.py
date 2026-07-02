from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.auth.dependencies import CurrentUser
from app.dependencies import SessionDep
from app.models.outfit import Outfit, OutfitStatus
from app.models.outfit_item import OutfitItem
from app.models.wardrobe_item import WardrobeItem
from app.recommendations.engine import generate_outfits
from app.schemas.outfit import OutfitResponse, OutfitUpdate
from app.schemas.recommendations import GenerateRequest, GenerateResponse, ScoredOutfit
from app.schemas.wardrobe import WardrobeItemResponse

router = APIRouter(prefix="/outfits", tags=["outfits"])


@router.post("/generate", response_model=GenerateResponse)
async def generate_outfit_recommendations(
    body: GenerateRequest,
    session: SessionDep,
    current_user: CurrentUser,
) -> GenerateResponse:
    context: dict[str, str] = {}
    if body.season:
        context["season"] = body.season
    if body.occasion:
        context["occasion"] = body.occasion

    results = await generate_outfits(
        session=session,
        user=current_user,
        context=context,
        count=body.count,
    )

    if not results:
        return GenerateResponse(outfits=[], context=context)

    responses = []
    for r in results:
        items = [WardrobeItemResponse.model_validate(it) for it in r["items"]]
        responses.append(
            ScoredOutfit(
                items=items,
                score=r["score"],
                breakdown=r["breakdown"],
            )
        )

    return GenerateResponse(outfits=responses, context=context)


@router.get("", response_model=list[OutfitResponse])
async def list_outfits(
    session: SessionDep,
    current_user: CurrentUser,
) -> list[OutfitResponse]:
    result = await session.execute(
        select(Outfit)
        .where(Outfit.user_id == current_user.id)
        .options(
            selectinload(Outfit.items)
            .selectinload(OutfitItem.item)
            .selectinload(WardrobeItem.item_tags)
        )
        .order_by(Outfit.created_at.desc())
    )
    outfits = result.scalars().all()
    return [OutfitResponse.model_validate(o) for o in outfits]


@router.get("/{outfit_id}", response_model=OutfitResponse)
async def get_outfit(
    outfit_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> OutfitResponse:
    result = await session.execute(
        select(Outfit)
        .where(
            Outfit.id == outfit_id,
            Outfit.user_id == current_user.id,
        )
        .options(
            selectinload(Outfit.items)
            .selectinload(OutfitItem.item)
            .selectinload(WardrobeItem.item_tags)
        )
    )
    outfit = result.scalar_one_or_none()
    if outfit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found")
    return OutfitResponse.model_validate(outfit)


@router.patch("/{outfit_id}", response_model=OutfitResponse)
async def update_outfit(
    outfit_id: int,
    body: OutfitUpdate,
    session: SessionDep,
    current_user: CurrentUser,
) -> OutfitResponse:
    result = await session.execute(
        select(Outfit)
        .where(
            Outfit.id == outfit_id,
            Outfit.user_id == current_user.id,
        )
        .options(
            selectinload(Outfit.items)
            .selectinload(OutfitItem.item)
            .selectinload(WardrobeItem.item_tags)
        )
    )
    outfit = result.scalar_one_or_none()
    if outfit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(outfit, field, value)

    await session.flush()
    return OutfitResponse.model_validate(outfit)


@router.delete("/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_outfit(
    outfit_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> None:
    result = await session.execute(
        select(Outfit).where(
            Outfit.id == outfit_id,
            Outfit.user_id == current_user.id,
        )
    )
    outfit = result.scalar_one_or_none()
    if outfit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found")
    await session.delete(outfit)
    await session.flush()
    return None


@router.post("/{outfit_id}/confirm-worn", response_model=OutfitResponse)
async def confirm_outfit_worn(
    outfit_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> OutfitResponse:
    result = await session.execute(
        select(Outfit)
        .where(
            Outfit.id == outfit_id,
            Outfit.user_id == current_user.id,
        )
        .options(
            selectinload(Outfit.items)
            .selectinload(OutfitItem.item)
            .selectinload(WardrobeItem.item_tags)
        )
    )
    outfit = result.scalar_one_or_none()
    if outfit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found")

    from datetime import datetime

    outfit.status = OutfitStatus.WORN
    outfit.confirmed_worn_at = datetime.now()
    await session.flush()
    return OutfitResponse.model_validate(outfit)
