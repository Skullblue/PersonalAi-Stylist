from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chat_history import ChatHistory
from app.models.outfit import Outfit
from app.models.outfit_item import OutfitItem
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.wardrobe_item import WardrobeItem

_MAX_HISTORY_MESSAGES = 10


async def build_system_prompt(session: AsyncSession, user: User) -> str:
    items = await _load_items(session, user.id)
    profile = await _load_profile(session, user.id)
    recent_outfits = await _load_recent_outfits(session, user.id)

    lines = [
        "You are an AI personal stylist assistant named StyleAI. You help users with outfit",
        "recommendations, style advice, and wardrobe management. Be friendly, concise, and",
        "specific. Reference the user's actual wardrobe items when giving advice.",
        "",
    ]

    # Wardrobe summary
    lines.append("=== USER'S WARDROBE ===")
    total = len(items)
    lines.append(f"Total items: {total}")
    if total > 0:
        cat_counts: dict[str, int] = {}
        for item in items:
            cat_name = item.category.name if item.category else "Unknown"
            cat_counts[cat_name] = cat_counts.get(cat_name, 0) + 1
        for cat, count in sorted(cat_counts.items()):
            lines.append(f"  - {cat}: {count}")
        lines.append("")
        lines.append("Items (color, season, occasion):")
        for item in items[:15]:
            cols = []
            if item.color:
                cols.append(item.color)
            if item.season:
                cols.append(item.season)
            if item.occasion:
                cols.append(item.occasion)
            if item.fabric:
                cols.append(item.fabric)
            if item.brand:
                cols.append(item.brand)
            lines.append(f"  - {item.category.name if item.category else '?'}: {', '.join(cols)}")
        if total > 15:
            lines.append(f"  ... and {total - 15} more items")

    # Profile preferences
    if profile:
        lines.append("")
        lines.append("=== USER'S STYLE PREFERENCES ===")
        if profile.preferred_fits:
            lines.append(f"  Preferred fits: {', '.join(profile.preferred_fits)}")
        if profile.colors_to_avoid:
            lines.append(f"  Colors to avoid: {', '.join(profile.colors_to_avoid)}")
        if profile.style_preferences:
            lines.append(f"  Style preferences: {profile.style_preferences}")
        if profile.budget_preference:
            lines.append(f"  Budget preference: {profile.budget_preference}")
        if profile.lifestyle:
            lines.append(f"  Lifestyle: {profile.lifestyle}")
        if profile.fashion_goals:
            lines.append(f"  Fashion goals: {', '.join(profile.fashion_goals)}")

    # Recent outfits
    if recent_outfits:
        lines.append("")
        lines.append("=== RECENT OUTFITS ===")
        for outfit in recent_outfits[:5]:
            item_names = []
            for oi in outfit.items:
                wi = oi.item
                if wi:
                    item_names.append(f"{wi.color} {wi.category.name if wi.category else 'item'}")
            score = f" (score: {outfit.score})" if outfit.score else ""
            lines.append(f"  - {', '.join(item_names)}{score}")

    lines.append("")
    lines.append(
        "When suggesting outfits, reference specific items from the wardrobe. "
        "Consider color coordination, season, occasion, and the user's preferences."
    )

    return "\n".join(lines)


def _format_history_message(msg: ChatHistory) -> dict[str, str]:
    return {
        "role": "user" if msg.sender.value == "user" else "assistant",
        "content": msg.message,
    }


async def load_conversation_history(session: AsyncSession, user_id: int) -> list[dict[str, str]]:
    result = await session.execute(
        select(ChatHistory)
        .where(ChatHistory.user_id == user_id)
        .order_by(ChatHistory.created_at.asc())
    )
    messages = result.scalars().all()
    return [_format_history_message(m) for m in messages[-_MAX_HISTORY_MESSAGES:]]


async def _load_items(session: AsyncSession, user_id: int) -> list[WardrobeItem]:
    result = await session.execute(
        select(WardrobeItem)
        .where(WardrobeItem.user_id == user_id, WardrobeItem.is_active)
        .options(selectinload(WardrobeItem.category))
    )
    return list(result.scalars().all())


async def _load_profile(session: AsyncSession, user_id: int) -> UserProfile | None:
    result = await session.execute(select(UserProfile).where(UserProfile.user_id == user_id))
    return result.scalar_one_or_none()


async def _load_recent_outfits(session: AsyncSession, user_id: int) -> list[Outfit]:
    result = await session.execute(
        select(Outfit)
        .where(Outfit.user_id == user_id)
        .options(
            selectinload(Outfit.items)
            .selectinload(OutfitItem.item)
            .selectinload(WardrobeItem.category)
        )
        .order_by(Outfit.created_at.desc())
        .limit(5)
    )
    return list(result.scalars().all())
