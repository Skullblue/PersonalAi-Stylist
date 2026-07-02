from __future__ import annotations

import pytest
from app.auth.password import hash_password
from app.models.category import Category
from app.models.user import User
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def test_category(session: AsyncSession) -> int:
    cat = Category(name="TestCategory")
    session.add(cat)
    await session.flush()
    return cat.id  # type: ignore[return-value]


@pytest.fixture
async def auth_client(
    client: AsyncClient,
    session: AsyncSession,
) -> AsyncClient:
    session.add(User(email="wardrobe@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "wardrobe@test.com", "password": "testpass123"}
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.mark.asyncio
async def test_create_item(auth_client: AsyncClient, test_category: int) -> None:
    response = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Navy",
            "season": "All-Season",
            "occasion": "Business Casual",
            "brand": "Uniqlo",
            "tags": ["work", "formal"],
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["color"] == "Navy"
    assert data["occasion"] == "Business Casual"
    assert data["tags"] == ["work", "formal"]
    assert data["image_path"].startswith("/wardrobe_images/user_")
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_create_item_without_tags(auth_client: AsyncClient, test_category: int) -> None:
    response = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "White",
            "season": "Summer",
            "occasion": "Casual",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["color"] == "White"
    assert data["tags"] == []


@pytest.mark.asyncio
async def test_list_items(auth_client: AsyncClient, test_category: int) -> None:
    await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Red",
            "season": "Spring",
            "occasion": "Party",
        },
    )
    await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Blue",
            "season": "Winter",
            "occasion": "Casual",
        },
    )
    response = await auth_client.get("/api/v1/wardrobe")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2


@pytest.mark.asyncio
async def test_list_items_pagination(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/v1/wardrobe?page=1&page_size=1")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 1
    assert len(data["items"]) <= 1


@pytest.mark.asyncio
async def test_list_items_filter_by_season(auth_client: AsyncClient, test_category: int) -> None:
    await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Green",
            "season": "Summer",
            "occasion": "Casual",
        },
    )
    response = await auth_client.get("/api/v1/wardrobe?season=Summer")
    assert response.status_code == 200
    data = response.json()
    assert all(i["season"] == "Summer" for i in data["items"])


@pytest.mark.asyncio
async def test_get_item(auth_client: AsyncClient, test_category: int) -> None:
    create_resp = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Black",
            "season": "All-Season",
            "occasion": "Formal",
        },
    )
    item_id = create_resp.json()["id"]
    response = await auth_client.get(f"/api/v1/wardrobe/{item_id}")
    assert response.status_code == 200
    assert response.json()["color"] == "Black"


@pytest.mark.asyncio
async def test_get_item_not_found(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/api/v1/wardrobe/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_item_other_user(
    client: AsyncClient, session: AsyncSession, test_category: int
) -> None:
    user1 = User(email="user1@test.com", password_hash=hash_password("testpass123"))
    user2 = User(email="user2@test.com", password_hash=hash_password("testpass123"))
    session.add_all([user1, user2])
    await session.flush()
    resp1 = await client.post(
        "/api/v1/auth/login", json={"email": "user1@test.com", "password": "testpass123"}
    )
    resp2 = await client.post(
        "/api/v1/auth/login", json={"email": "user2@test.com", "password": "testpass123"}
    )
    token1 = resp1.json()["access_token"]
    token2 = resp2.json()["access_token"]

    create_resp = await client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Gold",
            "season": "Autumn",
            "occasion": "Party",
        },
        headers={"Authorization": f"Bearer {token1}"},
    )
    item_id = create_resp.json()["id"]

    response = await client.get(
        f"/api/v1/wardrobe/{item_id}",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_item(auth_client: AsyncClient, test_category: int) -> None:
    create_resp = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Gray",
            "season": "All-Season",
            "occasion": "Casual",
        },
    )
    item_id = create_resp.json()["id"]
    response = await auth_client.patch(
        f"/api/v1/wardrobe/{item_id}",
        json={"color": "Charcoal", "brand": "Zara", "tags": ["updated"]},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["color"] == "Charcoal"
    assert data["brand"] == "Zara"
    assert data["tags"] == ["updated"]


@pytest.mark.asyncio
async def test_update_item_tags_clear(auth_client: AsyncClient, test_category: int) -> None:
    create_resp = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Pink",
            "season": "Spring",
            "occasion": "Casual",
            "tags": ["a", "b"],
        },
    )
    item_id = create_resp.json()["id"]
    response = await auth_client.patch(
        f"/api/v1/wardrobe/{item_id}",
        json={"tags": []},
    )
    assert response.status_code == 200
    assert response.json()["tags"] == []


@pytest.mark.asyncio
async def test_update_item_not_found(auth_client: AsyncClient) -> None:
    response = await auth_client.patch("/api/v1/wardrobe/99999", json={"color": "Red"})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_item_soft_delete(auth_client: AsyncClient, test_category: int) -> None:
    create_resp = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Purple",
            "season": "Winter",
            "occasion": "Casual",
        },
    )
    item_id = create_resp.json()["id"]
    delete_resp = await auth_client.delete(f"/api/v1/wardrobe/{item_id}")
    assert delete_resp.status_code == 204
    get_resp = await auth_client.get(f"/api/v1/wardrobe/{item_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_delete_item_not_found(auth_client: AsyncClient) -> None:
    response = await auth_client.delete("/api/v1/wardrobe/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_item_requires_auth(client: AsyncClient, test_category: int) -> None:
    response = await client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Red",
            "season": "Summer",
            "occasion": "Casual",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_upload_image(auth_client: AsyncClient, test_category: int) -> None:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (50, 50), color=(0, 128, 255)).save(buf, "JPEG")
    buf.seek(0)

    create_resp = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Teal",
            "season": "All-Season",
            "occasion": "Casual",
        },
    )
    item_id = create_resp.json()["id"]
    response = await auth_client.post(
        f"/api/v1/wardrobe/{item_id}/image",
        files={"file": ("test.jpg", buf, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["image_path"].startswith("/wardrobe_images/user_")
    assert data["image_path"].endswith(".jpg")
    assert data["id"] == item_id
    assert data["vision_data"] is not None
    assert "dominant_colors" in data["vision_data"]
    assert len(data["vision_data"]["dominant_colors"]) >= 1


@pytest.mark.asyncio
async def test_upload_image_invalid_type(auth_client: AsyncClient, test_category: int) -> None:
    create_resp = await auth_client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Teal",
            "season": "All-Season",
            "occasion": "Casual",
        },
    )
    item_id = create_resp.json()["id"]
    response = await auth_client.post(
        f"/api/v1/wardrobe/{item_id}/image",
        files={"file": ("test.txt", b"not-an-image", "text/plain")},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_upload_image_not_found(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        "/api/v1/wardrobe/99999/image",
        files={"file": ("test.jpg", b"fake", "image/jpeg")},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_upload_image_other_user(
    client: AsyncClient, session: AsyncSession, test_category: int
) -> None:
    user1 = User(email="upload1@test.com", password_hash=hash_password("testpass123"))
    user2 = User(email="upload2@test.com", password_hash=hash_password("testpass123"))
    session.add_all([user1, user2])
    await session.flush()
    resp1 = await client.post(
        "/api/v1/auth/login", json={"email": "upload1@test.com", "password": "testpass123"}
    )
    resp2 = await client.post(
        "/api/v1/auth/login", json={"email": "upload2@test.com", "password": "testpass123"}
    )
    token1 = resp1.json()["access_token"]
    token2 = resp2.json()["access_token"]

    create_resp = await client.post(
        "/api/v1/wardrobe",
        json={
            "category_id": test_category,
            "color": "Coral",
            "season": "Summer",
            "occasion": "Beach",
        },
        headers={"Authorization": f"Bearer {token1}"},
    )
    item_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/wardrobe/{item_id}/image",
        files={"file": ("test.jpg", b"fake", "image/jpeg")},
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_upload_image_requires_auth(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/wardrobe/1/image",
        files={"file": ("test.jpg", b"fake", "image/jpeg")},
    )
    assert response.status_code == 401
