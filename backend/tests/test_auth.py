from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient
from jose import jwt

from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_password

settings = get_settings()


class TestSignup:
    @pytest.mark.asyncio
    async def test_signup_success(self, async_client: AsyncClient, test_db):
        payload = {
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "StrongPass123!",
            "full_name": "New User",
        }

        response = await async_client.post("/api/v1/auth/signup", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert "user" in data
        assert "tokens" in data
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]
        assert data["tokens"]["token_type"] == "bearer"

    @pytest.mark.asyncio
    async def test_signup_duplicate_email(self, async_client: AsyncClient, test_db):
        existing_user = MagicMock()
        existing_user.id = uuid4()
        existing_user.email = "existing@example.com"
        test_db.execute.return_value.scalar_one_or_none.return_value = existing_user

        payload = {
            "email": "existing@example.com",
            "username": "anotheruser",
            "password": "StrongPass123!",
        }
        response = await async_client.post("/api/v1/auth/signup", json=payload)
        assert response.status_code == 409
        assert "Email already registered" in response.json()["detail"]


class TestLogin:
    @pytest.mark.asyncio
    async def test_login_success(self, async_client: AsyncClient, test_db):
        user_id = uuid4()
        now = datetime.now(timezone.utc)
        user = MagicMock()
        user.id = user_id
        user.email = "trader@example.com"
        user.username = "trader1"
        user.hashed_password = hash_password("CorrectPass123!")
        user.is_active = True
        user.full_name = None
        user.is_superuser = False
        user.trading_style = None
        user.risk_profile = None
        user.preferences = None
        user.created_at = now
        user.updated_at = now
        test_db.execute.return_value.scalar_one_or_none.return_value = user

        payload = {
            "email": "trader@example.com",
            "password": "CorrectPass123!",
        }
        response = await async_client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert "tokens" in data
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]

    @pytest.mark.asyncio
    async def test_login_invalid_password(self, async_client: AsyncClient, test_db):
        user = MagicMock()
        user.hashed_password = hash_password("CorrectPass123!")
        user.is_active = True
        test_db.execute.return_value.scalar_one_or_none.return_value = user

        payload = {
            "email": "trader@example.com",
            "password": "WrongPass123!",
        }
        response = await async_client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self, async_client: AsyncClient, test_db):
        test_db.execute.return_value.scalar_one_or_none.return_value = None
        payload = {
            "email": "nobody@example.com",
            "password": "AnyPass123!",
        }
        response = await async_client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401


class TestRefreshToken:
    @pytest.mark.asyncio
    async def test_refresh_token_success(self, async_client: AsyncClient, test_db):
        user_id = uuid4()
        refresh_token = create_refresh_token(
            data={"sub": str(user_id), "email": "user@example.com", "username": "user"}
        )

        existing_session = MagicMock()
        existing_session.refresh_token = refresh_token
        existing_session.is_active = True
        existing_session.user_id = user_id

        now = datetime.now(timezone.utc)
        user = MagicMock()
        user.id = user_id
        user.email = "user@example.com"
        user.username = "user"
        user.is_active = True
        user.full_name = None
        user.is_superuser = False
        user.trading_style = None
        user.risk_profile = None
        user.preferences = None
        user.created_at = now
        user.updated_at = now

        from unittest.mock import call
        test_db.execute.return_value.scalar_one_or_none.side_effect = [
            existing_session,
            user,
        ]

        payload = {"refresh_token": refresh_token}
        response = await async_client.post("/api/v1/auth/refresh", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert "tokens" in data
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]

    @pytest.mark.asyncio
    async def test_refresh_token_expired(self, async_client: AsyncClient, test_db):
        expired_token = jwt.encode(
            {
                "sub": str(uuid4()),
                "type": "refresh",
                "exp": datetime.now(timezone.utc) - timedelta(hours=1),
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        payload = {"refresh_token": expired_token}
        response = await async_client.post("/api/v1/auth/refresh", json=payload)
        assert response.status_code == 401


class TestGetProfile:
    @pytest.mark.asyncio
    async def test_get_profile_authenticated(self, async_client: AsyncClient, auth_headers, test_db):
        user_id = auth_headers["user_id"]
        user = MagicMock()
        user.id = user_id
        user.email = "test@example.com"
        user.username = "testuser"
        user.full_name = "Test User"
        user.is_active = True
        user.is_superuser = False
        user.trading_style = None
        user.risk_profile = None
        user.preferences = None
        user.created_at = datetime.now(timezone.utc)
        user.updated_at = datetime.now(timezone.utc)

        test_db.execute.return_value.scalar_one_or_none.return_value = user

        response = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": auth_headers["Authorization"]},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "test@example.com"
        assert data["username"] == "testuser"

    @pytest.mark.asyncio
    async def test_get_profile_unauthenticated(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/auth/me")
        assert response.status_code == 401
