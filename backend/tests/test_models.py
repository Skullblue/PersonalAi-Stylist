from __future__ import annotations

import pytest
from app.models.category import Category
from app.models.color_synonym import ColorSynonym
from app.models.outfit import Outfit, OutfitStatus
from app.models.outfit_item import OutfitItem
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.user_settings import UserSettings
from app.models.wardrobe_item import ConditionStatus, WardrobeItem
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_create_user(session: AsyncSession) -> None:
    user = User(email="test@example.com", password_hash="hashed_pwd")
    session.add(user)
    await session.flush()

    assert user.id is not None
    assert user.email == "test@example.com"

    result = await session.execute(select(User).where(User.id == user.id))
    fetched = result.scalar_one()
    assert fetched.email == "test@example.com"


@pytest.mark.asyncio
async def test_create_user_with_profile(session: AsyncSession) -> None:
    user = User(email="profile@test.com", password_hash="pwd")
    session.add(user)
    await session.flush()

    profile = UserProfile(
        user_id=user.id,
        preferred_fits=["Slim", "Regular"],
        colors_to_avoid=["Neon Green"],
    )
    session.add(profile)
    await session.flush()

    assert profile.user_id == user.id
    assert profile.preferred_fits == ["Slim", "Regular"]

    result = await session.execute(select(User).where(User.id == user.id))
    fetched = result.scalar_one()
    assert fetched.profile is not None
    assert fetched.profile.preferred_fits == ["Slim", "Regular"]


@pytest.mark.asyncio
async def test_create_user_with_settings(session: AsyncSession) -> None:
    user = User(email="settings@test.com", password_hash="pwd")
    session.add(user)
    await session.flush()

    settings = UserSettings(user_id=user.id)
    session.add(settings)
    await session.flush()

    assert settings.repeat_avoidance_days == 5
    assert settings.weight_learning_threshold == 3
    assert settings.weight_learning_window_days == 30


@pytest.mark.asyncio
async def test_create_category(session: AsyncSession) -> None:
    cat = Category(name="TestCategory")
    session.add(cat)
    await session.flush()

    assert cat.id is not None
    assert cat.name == "TestCategory"
    assert cat.is_active is True


@pytest.mark.asyncio
async def test_create_category_hierarchy(session: AsyncSession) -> None:
    parent = Category(name="Shoes")
    session.add(parent)
    await session.flush()

    child = Category(name="Sneakers", parent_id=parent.id)
    session.add(child)
    await session.flush()

    assert child.parent_id == parent.id
    assert child.parent.name == "Shoes"


@pytest.mark.asyncio
async def test_create_color_synonym(session: AsyncSession) -> None:
    syn = ColorSynonym(canonical_color="Black", synonym="Charcoal")
    session.add(syn)
    await session.flush()

    assert syn.id is not None
    assert syn.canonical_color == "Black"


@pytest.mark.asyncio
async def test_create_wardrobe_item(session: AsyncSession) -> None:
    user = User(email="wardrobe@test.com", password_hash="pwd")
    session.add(user)
    await session.flush()

    cat = Category(name="Shirts")
    session.add(cat)
    await session.flush()

    item = WardrobeItem(
        user_id=user.id,
        category_id=cat.id,
        color="Navy",
        image_path="/wardrobe_images/user_1/test.jpg",
        season="All-Season",
        occasion="Business Casual",
        brand="Uniqlo",
        favorite_level=4,
    )
    session.add(item)
    await session.flush()

    assert item.id is not None
    assert item.color == "Navy"
    assert item.condition_status == ConditionStatus.CLEAN
    assert item.is_active is True


@pytest.mark.asyncio
async def test_create_outfit_with_items(session: AsyncSession) -> None:
    user = User(email="outfit@test.com", password_hash="pwd")
    session.add(user)
    await session.flush()

    cat = Category(name="Shirts")
    session.add(cat)
    await session.flush()

    item1 = WardrobeItem(
        user_id=user.id,
        category_id=cat.id,
        color="Navy",
        image_path="/test/1.jpg",
        season="All-Season",
        occasion="Casual",
    )
    item2 = WardrobeItem(
        user_id=user.id,
        category_id=cat.id,
        color="White",
        image_path="/test/2.jpg",
        season="All-Season",
        occasion="Casual",
    )
    session.add_all([item1, item2])
    await session.flush()

    outfit = Outfit(user_id=user.id, score=87.4)
    session.add(outfit)
    await session.flush()

    oi1 = OutfitItem(outfit_id=outfit.id, item_id=item1.id)
    oi2 = OutfitItem(outfit_id=outfit.id, item_id=item2.id)
    session.add_all([oi1, oi2])
    await session.flush()

    assert outfit.status == OutfitStatus.SUGGESTED
    await session.refresh(outfit, ["items"])
    assert len(outfit.items) == 2


@pytest.mark.asyncio
async def test_append_only_preference_weights(session: AsyncSession) -> None:
    user = User(email="weights@test.com", password_hash="pwd")
    session.add(user)
    await session.flush()

    from app.models.preference_weight import PreferenceWeight, WeightSource

    w1 = PreferenceWeight(
        user_id=user.id,
        factor_name="color_harmony",
        weight_value=0.8,
        source=WeightSource.AUTO,
    )
    w2 = PreferenceWeight(
        user_id=user.id,
        factor_name="color_harmony",
        weight_value=0.7,
        source=WeightSource.MANUAL,
    )
    session.add_all([w1, w2])
    await session.flush()

    assert w1.id != w2.id


@pytest.mark.asyncio
async def test_cascade_delete_user(session: AsyncSession) -> None:
    user = User(email="cascade@test.com", password_hash="pwd")
    session.add(user)
    await session.flush()

    cat = Category(name="Test")
    session.add(cat)
    await session.flush()

    item = WardrobeItem(
        user_id=user.id,
        category_id=cat.id,
        color="Black",
        image_path="/test/x.jpg",
        season="All-Season",
        occasion="Casual",
    )
    session.add(item)
    await session.flush()

    profile = UserProfile(user_id=user.id)
    session.add(profile)
    await session.flush()

    await session.delete(user)
    await session.flush()

    result = await session.execute(select(User).where(User.id == user.id))
    assert result.scalar() is None

    result = await session.execute(select(UserProfile).where(UserProfile.user_id == user.id))
    assert result.scalar() is None

    result = await session.execute(select(WardrobeItem).where(WardrobeItem.user_id == user.id))
    assert result.scalar() is None
