from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from app.auth.password import hash_password
from app.models.chat_history import ChatHistory, SenderType
from app.models.user import User
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
async def auth_client_chat(client: AsyncClient, session: AsyncSession) -> AsyncClient:
    session.add(User(email="chat_test@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "chat_test@test.com", "password": "testpass123"},
    )
    token = resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
async def auth_headers(client: AsyncClient, session: AsyncSession) -> dict[str, str]:
    session.add(User(email="chat_headers@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "chat_headers@test.com", "password": "testpass123"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_send_message_requires_auth(client: AsyncClient) -> None:
    response = await client.post("/api/v1/chat", json={"message": "Hello"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_send_message_empty(auth_client_chat: AsyncClient) -> None:
    response = await auth_client_chat.post("/api/v1/chat", json={"message": ""})
    assert response.status_code == 422

    response = await auth_client_chat.post("/api/v1/chat", json={"message": "   "})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_send_message_llm_error_fallback(
    auth_client_chat: AsyncClient,
) -> None:
    with patch(
        "app.llm.client.LLMClient.chat_completion",
        AsyncMock(side_effect=RuntimeError("API error")),
    ):
        response = await auth_client_chat.post(
            "/api/v1/chat", json={"message": "What should I wear?"}
        )
    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert "trouble connecting" in data["reply"].lower()


@pytest.mark.asyncio
async def test_send_message_success(
    auth_client_chat: AsyncClient,
) -> None:
    with patch(
        "app.llm.client.LLMClient.chat_completion",
        AsyncMock(return_value="Try your navy shirt with blue jeans!"),
    ):
        response = await auth_client_chat.post(
            "/api/v1/chat", json={"message": "What should I wear today?"}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["reply"] == "Try your navy shirt with blue jeans!"


@pytest.mark.asyncio
async def test_chat_stores_both_messages(
    auth_client_chat: AsyncClient,
    session: AsyncSession,
) -> None:
    with patch(
        "app.llm.client.LLMClient.chat_completion",
        AsyncMock(return_value="Wear something casual."),
    ):
        response = await auth_client_chat.post(
            "/api/v1/chat", json={"message": "Help me pick an outfit"}
        )
    assert response.status_code == 200

    result = await session.execute(
        ChatHistory.__table__.select().order_by(ChatHistory.created_at.asc())  # type: ignore[attr-defined]
    )
    messages = result.fetchall()
    assert len(messages) == 2
    assert messages[0].sender == "user"
    assert messages[0].message == "Help me pick an outfit"
    assert messages[1].sender == "ai"
    assert messages[1].message == "Wear something casual."


@pytest.mark.asyncio
async def test_list_history_empty(auth_client_chat: AsyncClient) -> None:
    response = await auth_client_chat.get("/api/v1/chat")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert data["items"] == []


@pytest.mark.asyncio
async def test_list_history(
    auth_client_chat: AsyncClient,
    session: AsyncSession,
) -> None:
    user_result = await session.execute(
        User.__table__.select().where(User.email == "chat_test@test.com")  # type: ignore[attr-defined]
    )
    user = user_result.fetchone()
    user_id = user.id

    session.add(ChatHistory(user_id=user_id, sender=SenderType.USER, message="Hello"))
    session.add(ChatHistory(user_id=user_id, sender=SenderType.AI, message="Hi there!"))
    await session.flush()

    response = await auth_client_chat.get("/api/v1/chat")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert data["items"][0]["message"] == "Hi there!"


@pytest.mark.asyncio
async def test_list_history_requires_auth(client: AsyncClient) -> None:
    response = await client.get("/api/v1/chat")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_send_message_preserves_context(
    auth_client_chat: AsyncClient,
) -> None:
    call_args_list: list[list[dict[str, str]]] = []

    async def mock_chat_completion(
        self,  # noqa: ARG001
        messages: list[dict[str, str]],  # noqa: ARG001
    ) -> str:
        call_args_list.append(messages)
        return "Great choice!"

    with patch("app.llm.client.LLMClient.chat_completion", mock_chat_completion):
        response = await auth_client_chat.post("/api/v1/chat", json={"message": "Pick an outfit"})
    assert response.status_code == 200

    assert len(call_args_list) == 1
    sent_messages = call_args_list[0]
    roles = [m["role"] for m in sent_messages]
    assert "system" in roles
    assert "user" in roles

    system_idx = roles.index("system")
    content = sent_messages[system_idx]["content"]
    assert "WARDROBE" in content or "stylist" in content.lower()
