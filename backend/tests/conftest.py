from collections.abc import AsyncGenerator, Generator
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from jose import jwt

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.core.dependencies import get_db, get_redis

settings = get_settings()


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_db() -> AsyncMock:
    mock_session = AsyncMock()
    mock_session.__aenter__.return_value = mock_session
    mock_session.__aexit__.return_value = None
    mock_session.execute.return_value = MagicMock()
    mock_session.execute.return_value.scalar_one_or_none.return_value = None
    mock_session.execute.return_value.scalars.return_value.all.return_value = []
    mock_session.execute.return_value.scalar.return_value = None
    mock_session.execute.return_value.all.return_value = []
    mock_session.execute.return_value.first.return_value = None

    _added_objects: list[Any] = []

    def _track_add(obj: Any) -> None:
        _added_objects.append(obj)

    async def _apply_defaults(*args: Any, **kwargs: Any) -> None:
        for obj in _added_objects:
            if hasattr(obj, "id") and getattr(obj, "id", None) is None:
                obj.id = uuid4()
            if hasattr(obj, "is_active") and getattr(obj, "is_active", None) is None:
                obj.is_active = True
            if hasattr(obj, "is_superuser") and getattr(obj, "is_superuser", None) is None:
                obj.is_superuser = False
            if hasattr(obj, "created_at") and getattr(obj, "created_at", None) is None:
                obj.created_at = datetime.now(timezone.utc)
            if hasattr(obj, "updated_at") and getattr(obj, "updated_at", None) is None:
                obj.updated_at = datetime.now(timezone.utc)

    mock_session.add = _track_add
    mock_session.flush = AsyncMock(side_effect=_apply_defaults)
    mock_session.refresh = AsyncMock(side_effect=_apply_defaults)
    mock_session.commit = AsyncMock()
    mock_session.close = AsyncMock()
    return mock_session


@pytest.fixture
def app(test_db: AsyncMock):
    with patch("app.core.dependencies.redis_client", None):
        from app.main import create_application
        app = create_application()
        app.dependency_overrides[get_db] = lambda: test_db
        from app.core.dependencies import get_redis
        app.dependency_overrides[get_redis] = lambda: AsyncMock()
        yield app


@pytest_asyncio.fixture
async def async_client(app) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest_asyncio.fixture
async def test_redis():
    mock_redis = AsyncMock()
    mock_redis.get.return_value = None
    mock_redis.setex.return_value = True
    mock_redis.ping.return_value = True
    mock_redis.close.return_value = None

    with patch("app.core.dependencies.get_redis_client", return_value=mock_redis):
        yield mock_redis


@pytest.fixture
def auth_headers() -> dict[str, str]:
    user_id = str(uuid4())
    token = create_access_token(
        data={
            "sub": user_id,
            "email": "test@example.com",
            "username": "testuser",
            "type": "access",
        },
    )
    return {"Authorization": f"Bearer {token}", "user_id": user_id}


@pytest_asyncio.fixture
async def sample_user(test_db) -> dict[str, Any]:
    user_id = str(uuid4())
    return {
        "id": user_id,
        "email": "trader@example.com",
        "username": "trader1",
        "full_name": "Test Trader",
        "hashed_password": hash_password("SecurePass123!"),
        "is_active": True,
        "is_superuser": False,
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }


@pytest_asyncio.fixture
async def sample_chat_session(sample_user) -> dict[str, Any]:
    return {
        "session_id": str(uuid4()),
        "user_id": sample_user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "context": {},
        "user_preferences": {},
    }


@pytest.fixture
def sample_quote_data() -> dict[str, Any]:
    return {
        "symbol": "NIFTY",
        "last_price": 22350.75,
        "change": 125.50,
        "change_percentage": 0.56,
        "open": 22250.00,
        "high": 22400.00,
        "low": 22200.00,
        "close": 22225.25,
        "volume": 1250000,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "bid": 22350.00,
        "ask": 22351.50,
        "previous_close": 22225.25,
        "52_week_high": 25000.00,
        "52_week_low": 19500.00,
    }


@pytest.fixture
def sample_candle_data() -> list[list[Any]]:
    base_price = 22000.0
    candles = []
    for i in range(60):
        o = base_price + i * 10
        h = o + 50 + (i % 5) * 10
        l = o - 30 - (i % 3) * 10
        c = o + 20 + (i % 4) * 5
        candles.append([
            f"2024-01-{i+1:02d}T00:00:00Z",
            o, h, l, c, 100000 + i * 500,
        ])
    return candles


@pytest.fixture
def sample_portfolio() -> dict[str, Any]:
    return {
        "id": str(uuid4()),
        "user_id": str(uuid4()),
        "total_value": 500000.00,
        "cash_balance": 100000.00,
        "total_pnl": 25000.50,
        "positions": [
            {
                "symbol": "RELIANCE",
                "quantity": 100,
                "avg_price": 2500.00,
                "current_price": 2600.00,
                "unrealized_pnl": 10000.00,
            },
            {
                "symbol": "TCS",
                "quantity": 50,
                "avg_price": 3500.00,
                "current_price": 3400.00,
                "unrealized_pnl": -5000.00,
            },
        ],
    }


@pytest.fixture
def mock_upstox():
    with patch("app.services.upstox.UpstoxClient") as mock:
        instance = mock.return_value
        instance.get_quote = AsyncMock(return_value={
            "symbol": "NIFTY",
            "last_price": 22350.75,
            "change": 125.50,
            "change_percentage": 0.56,
            "open": 22250.00,
            "high": 22400.00,
            "low": 22200.00,
            "close": 22225.25,
            "volume": 1250000,
        })
        instance.get_candles = AsyncMock(return_value=[
            ["2024-01-01T00:00:00Z", 22000.0, 22100.0, 21900.0, 22050.0, 100000],
            ["2024-01-02T00:00:00Z", 22050.0, 22150.0, 21950.0, 22100.0, 110000],
        ])
        instance.get_option_chain = AsyncMock(return_value=[
            {"strike": 22000, "type": "CE", "ltp": 150.0, "volume": 5000},
            {"strike": 22000, "type": "PE", "ltp": 120.0, "volume": 4500},
        ])
        instance.get_market_depth = AsyncMock(return_value={
            "bids": [{"price": 22350, "quantity": 500}],
            "asks": [{"price": 22351, "quantity": 300}],
        })
        instance.search_symbols = AsyncMock(return_value=[
            {"symbol": "NIFTY", "name": "Nifty 50 Index", "exchange": "NSE"},
        ])
        instance.get_ltp = AsyncMock(return_value=22350.75)
        instance.close = AsyncMock()
        yield instance
