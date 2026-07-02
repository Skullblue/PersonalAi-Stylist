from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback import Feedback
from app.models.outfit import Outfit
from app.models.outfit_item import OutfitItem
from app.models.preference_weight import PreferenceWeight, WeightSource
from app.models.wardrobe_item import WardrobeItem


async def learn_from_feedback(session: AsyncSession, feedback: Feedback) -> list[PreferenceWeight]:
    outfit_result = await session.execute(select(Outfit).where(Outfit.id == feedback.outfit_id))
    outfit = outfit_result.scalar_one_or_none()
    if outfit is None:
        return []

    items_result = await session.execute(
        select(WardrobeItem)
        .join(OutfitItem, OutfitItem.item_id == WardrobeItem.id)
        .where(OutfitItem.outfit_id == feedback.outfit_id)
    )
    items = list(items_result.scalars().all())
    if not items:
        return []

    liked = feedback.value.lower() in ("like", "5", "4", "good", "yes", "true", "1")

    weights_created: list[PreferenceWeight] = []
    for item in items:
        adjustments = _compute_adjustments(item, liked)
        for factor_name, delta in adjustments.items():
            pw = PreferenceWeight(
                user_id=outfit.user_id,
                factor_name=factor_name,
                weight_value=delta,
                source=WeightSource.AUTO,
            )
            session.add(pw)
            weights_created.append(pw)

    await session.flush()
    return weights_created


def _compute_adjustments(item: WardrobeItem, liked: bool) -> dict[str, float]:
    direction = 0.05 if liked else -0.05
    adjustments: dict[str, float] = {}

    if item.season:
        adjustments["season_match"] = direction
    if item.occasion:
        adjustments["occasion_match"] = direction
    if item.color:
        adjustments["color_avoidance"] = direction
    if item.favorite_level:
        adjustments["favorite_level"] = direction * (item.favorite_level / 5.0)
    if item.condition_status:
        adjustments["condition"] = direction
    if item.fit or item.style:
        adjustments["style_preference"] = direction

    return adjustments
