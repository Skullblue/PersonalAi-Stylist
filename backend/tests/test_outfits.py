from __future__ import annotations

import pytest
from app.auth.password import hash_password
from app.models.category import Category
from app.models.outfit import Outfit, OutfitStatus
from app.models.outfit_item import OutfitItem
from app.models.user import User
from app.models.wardrobe_item import WardrobeItem
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def test_user(session: AsyncSession) -> User:
    user = User(email="outfits_test@test.com", password_hash=hash_password("testpass123"))
    session.add(user)
    await session.flush()
    return user


@pytest.fixture
async def categories(session: AsyncSession) -> dict[str, int]:
    names = ["Shirts", "T-Shirts", "Pants", "Jeans", "Jackets", "Shoes"]
    cats = {}
    for name in names:
        cat = Category(name=name)
        session.add(cat)
        await session.flush()
        cats[name] = cat.id
    return cats


@pytest.fixture
async def wardrobe_items(
    session: AsyncSession, categories: dict[str, int], test_user: User
) -> list[int]:
    items_data = [
        {
            "category_id": categories["Shirts"],
            "color": "White",
            "season": "All-Season",
            "occasion": "Casual",
        },
        {
            "category_id": categories["T-Shirts"],
            "color": "Navy",
            "season": "Summer",
            "occasion": "Casual",
        },
        {
            "category_id": categories["Pants"],
            "color": "Black",
            "season": "All-Season",
            "occasion": "Casual",
        },
        {
            "category_id": categories["Jeans"],
            "color": "Blue",
            "season": "All-Season",
            "occasion": "Casual",
        },
        {
            "category_id": categories["Jackets"],
            "color": "Black",
            "season": "Winter",
            "occasion": "Semi-Formal",
        },
        {
            "category_id": categories["Shoes"],
            "color": "Brown",
            "season": "All-Season",
            "occasion": "Casual",
        },
    ]
    ids = []
    for data in items_data:
        item = WardrobeItem(
            user_id=test_user.id,
            image_path="/wardrobe_images/test.jpg",
            **data,
        )
        session.add(item)
        await session.flush()
        ids.append(item.id)
    return ids


@pytest.fixture
async def auth_client_outfits(
    client: AsyncClient,
    test_user: User,  # noqa: ARG001
) -> AsyncClient:
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "outfits_test@test.com", "password": "testpass123"},
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.mark.asyncio
async def test_generate_outfits(
    auth_client_outfits: AsyncClient,
    wardrobe_items: list[int],  # noqa: ARG001
) -> None:
    response = await auth_client_outfits.post(
        "/api/v1/outfits/generate",
        json={"season": "Summer", "occasion": "Casual", "count": 3},
    )
    assert response.status_code == 200
    data = response.json()
    assert "outfits" in data
    assert len(data["outfits"]) <= 3


@pytest.mark.asyncio
async def test_generate_empty_context(
    auth_client_outfits: AsyncClient,
    wardrobe_items: list[int],  # noqa: ARG001
) -> None:
    response = await auth_client_outfits.post(
        "/api/v1/outfits/generate",
        json={"count": 5},
    )
    assert response.status_code == 200
    data = response.json()
    assert "outfits" in data


@pytest.mark.asyncio
async def test_generate_requires_auth(client: AsyncClient) -> None:
    response = await client.post("/api/v1/outfits/generate", json={})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_outfits_empty(auth_client_outfits: AsyncClient) -> None:
    response = await auth_client_outfits.get("/api/v1/outfits")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_outfit_not_found(auth_client_outfits: AsyncClient) -> None:
    response = await auth_client_outfits.get("/api/v1/outfits/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_outfit_not_found(auth_client_outfits: AsyncClient) -> None:
    response = await auth_client_outfits.delete("/api/v1/outfits/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_confirm_worn_not_found(auth_client_outfits: AsyncClient) -> None:
    response = await auth_client_outfits.post("/api/v1/outfits/99999/confirm-worn")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_and_get_outfit(
    auth_client_outfits: AsyncClient,
    session: AsyncSession,
    test_user: User,
    wardrobe_items: list[int],
) -> None:
    outfit = Outfit(user_id=test_user.id, score=0.85)
    session.add(outfit)
    await session.flush()

    for item_id in wardrobe_items[:2]:
        session.add(OutfitItem(outfit_id=outfit.id, item_id=item_id))
    await session.flush()

    response = await auth_client_outfits.get(f"/api/v1/outfits/{outfit.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["score"] == 0.85
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_confirm_worn(
    auth_client_outfits: AsyncClient,
    session: AsyncSession,
    test_user: User,
    wardrobe_items: list[int],  # noqa: ARG001
) -> None:
    outfit = Outfit(user_id=test_user.id, status=OutfitStatus.SUGGESTED)
    session.add(outfit)
    await session.flush()

    response = await auth_client_outfits.post(f"/api/v1/outfits/{outfit.id}/confirm-worn")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "worn"
    assert data["confirmed_worn_at"] is not None


@pytest.mark.asyncio
async def test_update_outfit(
    auth_client_outfits: AsyncClient,
    session: AsyncSession,
    test_user: User,
    wardrobe_items: list[int],  # noqa: ARG001
) -> None:
    outfit = Outfit(user_id=test_user.id, score=0.5)
    session.add(outfit)
    await session.flush()

    response = await auth_client_outfits.patch(
        f"/api/v1/outfits/{outfit.id}",
        json={"score": 0.95, "status": "worn"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["score"] == 0.95
    assert data["status"] == "worn"


@pytest.mark.asyncio
async def test_delete_outfit(
    auth_client_outfits: AsyncClient,
    session: AsyncSession,
    test_user: User,
    wardrobe_items: list[int],  # noqa: ARG001
) -> None:
    outfit = Outfit(user_id=test_user.id)
    session.add(outfit)
    await session.flush()

    response = await auth_client_outfits.delete(f"/api/v1/outfits/{outfit.id}")
    assert response.status_code == 204
