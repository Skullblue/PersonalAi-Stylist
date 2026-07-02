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

_EMAIL = "feedback_test@test.com"
_PASSWORD = "testpass123"


@pytest.fixture
async def test_user(session: AsyncSession) -> User:
    user = User(email=_EMAIL, password_hash=hash_password(_PASSWORD))
    session.add(user)
    await session.flush()
    return user


@pytest.fixture
async def auth_client_feedback(
    client: AsyncClient,
    test_user: User,  # noqa: ARG001
) -> AsyncClient:
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": _EMAIL, "password": _PASSWORD},
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
async def outfit_id(session: AsyncSession, test_user: User) -> int:
    cat = Category(name="Shirts")
    session.add(cat)
    await session.flush()

    item = WardrobeItem(
        user_id=test_user.id,
        category_id=cat.id,
        color="Navy",
        image_path="/wardrobe_images/test.jpg",
        season="All-Season",
        occasion="Casual",
    )
    session.add(item)
    await session.flush()

    outfit = Outfit(user_id=test_user.id, status=OutfitStatus.SUGGESTED)
    session.add(outfit)
    await session.flush()

    session.add(OutfitItem(outfit_id=outfit.id, item_id=item.id))
    await session.flush()

    return outfit.id


@pytest.mark.asyncio
async def test_create_feedback(auth_client_feedback: AsyncClient, outfit_id: int) -> None:
    response = await auth_client_feedback.post(
        "/api/v1/feedback",
        json={
            "outfit_id": outfit_id,
            "type": "explicit",
            "value": "like",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["outfit_id"] == outfit_id
    assert data["type"] == "explicit"
    assert data["value"] == "like"
    assert data["user_id"] is not None


@pytest.mark.asyncio
async def test_create_feedback_invalid_type(
    auth_client_feedback: AsyncClient, outfit_id: int
) -> None:
    response = await auth_client_feedback.post(
        "/api/v1/feedback",
        json={
            "outfit_id": outfit_id,
            "type": "invalid",
            "value": "like",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_feedback_other_users_outfit(
    client: AsyncClient, session: AsyncSession, outfit_id: int
) -> None:
    session.add(User(email="other_feedback@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "other_feedback@test.com", "password": "testpass123"},
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"

    response = await client.post(
        "/api/v1/feedback",
        json={
            "outfit_id": outfit_id,
            "type": "explicit",
            "value": "like",
        },
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_feedback_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/feedback",
        json={"outfit_id": 1, "type": "explicit", "value": "like"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_feedback_empty(auth_client_feedback: AsyncClient) -> None:
    response = await auth_client_feedback.get("/api/v1/feedback")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_list_feedback(auth_client_feedback: AsyncClient, outfit_id: int) -> None:
    await auth_client_feedback.post(
        "/api/v1/feedback",
        json={"outfit_id": outfit_id, "type": "explicit", "value": "like"},
    )
    await auth_client_feedback.post(
        "/api/v1/feedback",
        json={"outfit_id": outfit_id, "type": "implicit", "value": "1"},
    )

    response = await auth_client_feedback.get("/api/v1/feedback")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
