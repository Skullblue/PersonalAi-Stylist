from __future__ import annotations

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_factory
from app.models.category import Category
from app.models.color_synonym import ColorSynonym

CATEGORIES = [
    "Shirts",
    "T-Shirts",
    "Pants",
    "Jeans",
    "Trousers",
    "Shorts",
    "Jackets",
    "Hoodies",
    "Suits",
    "Shoes",
    "Sneakers",
    "Boots",
    "Watches",
    "Bracelets",
    "Rings",
    "Chains",
    "Belts",
    "Sunglasses",
    "Bags",
    "Hats",
]

COLOR_SYNONYMS: dict[str, list[str]] = {
    "Black": ["Charcoal", "Jet Black", "Onyx", "Ebony", "Midnight"],
    "White": ["Ivory", "Cream", "Off-White", "Eggshell", "Snow"],
    "Navy": ["Navy Blue", "Midnight Blue", "Dark Blue"],
    "Blue": ["Royal Blue", "Sky Blue", "Steel Blue", "Cobalt", "Denim Blue"],
    "Red": ["Crimson", "Burgundy", "Maroon", "Scarlet", "Ruby"],
    "Green": ["Olive", "Forest Green", "Emerald", "Lime", "Sage"],
    "Grey": ["Gray", "Silver", "Smoke", "Slate", "Ash", "Grey"],
    "Brown": ["Tan", "Khaki", "Beige", "Camel", "Chocolate", "Mahogany"],
    "Beige": ["Cream", "Tan", "Sand", "Khaki"],
    "Purple": ["Lavender", "Plum", "Violet", "Mauve"],
    "Pink": ["Rose", "Blush", "Magenta", "Coral"],
    "Yellow": ["Gold", "Mustard", "Amber", "Sunflower"],
    "Orange": ["Tangerine", "Peach", "Apricot", "Rust"],
    "Teal": ["Turquoise", "Mint", "Cyan", "Aqua"],
}

DEFAULT_SETTINGS = {
    "repeat_avoidance_days": 5,
    "weight_learning_threshold": 3,
    "weight_learning_window_days": 30,
}


async def seed_categories(session: AsyncSession) -> None:
    result = await session.execute(select(Category).limit(1))
    if result.scalar():
        return

    for name in CATEGORIES:
        session.add(Category(name=name))


async def seed_color_synonyms(session: AsyncSession) -> None:
    result = await session.execute(select(ColorSynonym).limit(1))
    if result.scalar():
        return

    for canonical, synonyms in COLOR_SYNONYMS.items():
        for synonym in synonyms:
            session.add(ColorSynonym(canonical_color=canonical, synonym=synonym))


async def seed() -> None:
    async with async_session_factory() as session:
        await seed_categories(session)
        await seed_color_synonyms(session)
        await session.commit()
        print("Seed data inserted successfully.")


if __name__ == "__main__":
    asyncio.run(seed())
