from __future__ import annotations

from datetime import UTC

import pytest
from app.auth.password import hash_password, verify_password
from app.auth.token import create_access_token, create_refresh_token, verify_token
from app.models.user import User
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class TestPassword:
    def test_hash_and_verify(self) -> None:
        hashed = hash_password("testpass123")
        assert hashed != "testpass123"
        assert verify_password("testpass123", hashed)
        assert not verify_password("wrongpass", hashed)


class TestToken:
    def test_create_and_verify_access_token(self) -> None:
        token = create_access_token(subject="42")
        payload = verify_token(token)
        assert payload["sub"] == "42"
        assert payload["type"] == "access"
        assert "exp" in payload

    def test_create_and_verify_refresh_token(self) -> None:
        token = create_refresh_token(subject="42")
        payload = verify_token(token)
        assert payload["sub"] == "42"
        assert payload["type"] == "refresh"
        assert "exp" in payload

    def test_invalid_token_returns_empty_dict(self) -> None:
        payload = verify_token("invalid.token.here")
        assert payload == {}


@pytest.mark.asyncio
async def test_signup(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/signup", json={"email": "new@test.com", "password": "password123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new@test.com"
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_signup_duplicate_email(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="dup@test.com", password_hash=hash_password("password123")))
    await session.flush()
    response = await client.post(
        "/api/v1/auth/signup", json={"email": "dup@test.com", "password": "password123"}
    )
    assert response.status_code == 409
    assert "already registered" in response.text.lower()


@pytest.mark.asyncio
async def test_signup_weak_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/signup", json={"email": "weak@test.com", "password": "short"}
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="login@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    response = await client.post(
        "/api/v1/auth/login", json={"email": "login@test.com", "password": "testpass123"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "login@test.com"
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="wrong@test.com", password_hash=hash_password("correctpass")))
    await session.flush()
    response = await client.post(
        "/api/v1/auth/login", json={"email": "wrong@test.com", "password": "wrongpass"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "noone@test.com", "password": "password123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="refresh@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "refresh@test.com", "password": "testpass123"}
    )
    refresh_token = login_resp.json()["refresh_token"]
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_refresh_invalid_token(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": "totally.invalid.token"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="me@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "me@test.com", "password": "testpass123"}
    )
    access_token = login_resp.json()["access_token"]
    response = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "me@test.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client: AsyncClient) -> None:
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="logout@test.com", password_hash=hash_password("testpass123")))
    await session.flush()
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "logout@test.com", "password": "testpass123"}
    )
    access_token = login_resp.json()["access_token"]
    response = await client.post(
        "/api/v1/auth/logout", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_forgot_password(client: AsyncClient, session: AsyncSession) -> None:
    session.add(User(email="forgot@test.com", password_hash=hash_password("oldpass123")))
    await session.flush()
    response = await client.post("/api/v1/auth/forgot-password", json={"email": "forgot@test.com"})
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_forgot_password_nonexistent_email(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/forgot-password", json={"email": "nobody@test.com"})
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_reset_password(client: AsyncClient, session: AsyncSession) -> None:
    from datetime import datetime, timedelta

    from app.auth.password import hash_password as hp
    from app.models.password_reset_token import PasswordResetToken

    user = User(email="resetpw@test.com", password_hash=hp("oldpass123"))
    session.add(user)
    await session.flush()

    raw_token = "valid-reset-token-12345"
    reset = PasswordResetToken(
        user_id=user.id,
        token_hash=hp(raw_token),
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    session.add(reset)
    await session.flush()

    response = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "newsecurepass123"},
    )
    assert response.status_code == 204

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "resetpw@test.com", "password": "newsecurepass123"},
    )
    assert login_resp.status_code == 200


@pytest.mark.asyncio
async def test_reset_password_invalid_token(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": "invalid-token", "new_password": "newsecurepass123"},
    )
    assert response.status_code == 400
