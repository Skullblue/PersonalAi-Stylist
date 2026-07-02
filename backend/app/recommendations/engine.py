from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.category import Category
from app.models.outfit import Outfit
from app.models.preference_weight import PreferenceWeight
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.wardrobe_item import WardrobeItem
from app.recommendations.scoring import score_item, score_outfit

_CATEGORY_SLOTS: dict[str, str] = {
    "Shirts": "top",
    "T-Shirts": "top",
    "Hoodies": "top",
    "Pants": "bottom",
    "Jeans": "bottom",
    "Trousers": "bottom",
    "Shorts": "bottom",
    "Jackets": "outerwear",
    "Suits": "outerwear",
    "Shoes": "footwear",
    "Sneakers": "footwear",
    "Boots": "footwear",
    "Watches": "accessory",
    "Bracelets": "accessory",
    "Rings": "accessory",
    "Chains": "accessory",
    "Belts": "accessory",
    "Sunglasses": "accessory",
    "Bags": "accessory",
    "Hats": "accessory",
}

_MAX_ITEMS_PER_SLOT = 10
_MAX_OUTFITS = 10
_REPEAT_AVOIDANCE_DAYS = 5

_TOP_SLOTS = {"top"}
_BOTTOM_SLOTS = {"bottom"}
_OPTIONAL_SLOTS = {"outerwear", "footwear", "accessory"}
_REQUIRED_SLOTS = _TOP_SLOTS | _BOTTOM_SLOTS


async def _load_category_slots(session: AsyncSession) -> dict[str, str]:
    result = await session.execute(select(Category))
    categories = result.scalars().all()
    slots: dict[str, str] = {}
    for cat in categories:
        slot = _CATEGORY_SLOTS.get(cat.name)
        if slot:
            slots[cat.name] = slot
    return slots


async def _load_recent_item_ids(session: AsyncSession, user_id: int) -> set[int]:
    since = datetime.now() - timedelta(days=_REPEAT_AVOIDANCE_DAYS)
    result = await session.execute(
        select(Outfit)
        .where(
            Outfit.user_id == user_id,
            Outfit.confirmed_worn_at >= since,
        )
        .options(selectinload(Outfit.items))
    )
    outfits = result.scalars().all()
    recent: set[int] = set()
    for outfit in outfits:
        for oi in outfit.items:
            recent.add(oi.item_id)
    return recent


async def _load_preference_weights(session: AsyncSession, user_id: int) -> list[PreferenceWeight]:
    result = await session.execute(
        select(PreferenceWeight)
        .where(PreferenceWeight.user_id == user_id)
        .order_by(PreferenceWeight.created_at.desc())
    )
    return list(result.scalars().all())


async def _load_user_profile(session: AsyncSession, user_id: int) -> UserProfile | None:
    result = await session.execute(select(UserProfile).where(UserProfile.user_id == user_id))
    return result.scalar_one_or_none()


async def _load_wardrobe_items(session: AsyncSession, user_id: int) -> list[WardrobeItem]:
    result = await session.execute(
        select(WardrobeItem)
        .where(
            WardrobeItem.user_id == user_id,
            WardrobeItem.is_active,
        )
        .options(selectinload(WardrobeItem.item_tags))
    )
    return list(result.scalars().all())


async def generate_outfits(
    session: AsyncSession,
    user: User,
    context: dict[str, str] | None = None,
    count: int = _MAX_OUTFITS,
) -> list[dict[str, Any]]:
    context = context or {}
    profile = await _load_user_profile(session, user.id)
    items = await _load_wardrobe_items(session, user.id)
    recent_ids = await _load_recent_item_ids(session, user.id)
    category_slots = await _load_category_slots(session)

    slot_map: dict[int, str] = {}
    for item in items:
        cat_slot = await _resolve_slot(session, item.category_id, category_slots)
        if cat_slot:
            slot_map[item.id] = cat_slot

    if not _REQUIRED_SLOTS.intersection(set(slot_map.values())):
        return []

    slot_items: dict[str, list[WardrobeItem]] = {}
    for item in items:
        slot = slot_map.get(item.id)
        if slot:
            slot_items.setdefault(slot, []).append(item)

    for slot in slot_items:
        scored = []
        for item in slot_items[slot]:
            s = score_item(item, context, profile, recent_ids)
            scored.append((s["_total"], item))
        scored.sort(key=lambda x: x[0], reverse=True)
        slot_items[slot] = [it for _, it in scored[:_MAX_ITEMS_PER_SLOT]]

    candidates = _build_candidates(slot_items)
    scored_outfits = []
    for candidate in candidates:
        s = score_outfit(candidate, context, profile, recent_ids)
        scored_outfits.append((s["_total"], candidate, s))

    scored_outfits.sort(key=lambda x: x[0], reverse=True)
    top = scored_outfits[:count]

    results = []
    for score_val, outfit_items, breakdown in top:
        breakdown.pop("_total", None)
        results.append(
            {
                "score": round(score_val, 4),
                "items": outfit_items,
                "breakdown": {k: round(v, 4) for k, v in breakdown.items()},
            }
        )
    return results


async def _resolve_slot(
    session: AsyncSession, category_id: int, category_slots: dict[str, str]
) -> str | None:
    result = await session.execute(select(Category).where(Category.id == category_id))
    cat = result.scalar_one_or_none()
    if cat is None:
        return None
    return category_slots.get(cat.name)


def _build_candidates(
    slot_items: dict[str, list[WardrobeItem]],
) -> list[list[WardrobeItem]]:
    tops = _pick_slot(slot_items, _TOP_SLOTS)
    bottoms = _pick_slot(slot_items, _BOTTOM_SLOTS)
    outerwears = _pick_slot(slot_items, {"outerwear"})
    footwears = _pick_slot(slot_items, {"footwear"})
    accessories = _pick_slot(slot_items, {"accessory"})

    if not tops or not bottoms:
        return []

    candidates: list[list[WardrobeItem]] = []
    for top in tops[:5]:
        for bottom in bottoms[:5]:
            outer_list: list[WardrobeItem | None] = outerwears[:3] if outerwears else [None]  # type: ignore[assignment]
            foot_list: list[WardrobeItem | None] = footwears[:3] if footwears else [None]  # type: ignore[assignment]
            acc_list: list[WardrobeItem | None] = accessories[:2] if accessories else [None]  # type: ignore[assignment]
            for outer in outer_list:
                for foot in foot_list:
                    for acc in acc_list:
                        combo: list[WardrobeItem] = [top, bottom]
                        if outer is not None:
                            combo.append(outer)
                        if foot is not None:
                            combo.append(foot)
                        if acc is not None:
                            combo.append(acc)
                        candidates.append(combo)
    return candidates


def _pick_slot(
    slot_items: dict[str, list[WardrobeItem]], slot_names: set[str]
) -> list[WardrobeItem]:
    result: list[WardrobeItem] = []
    for name, items in slot_items.items():
        if name in slot_names:
            result.extend(items)
    return result
