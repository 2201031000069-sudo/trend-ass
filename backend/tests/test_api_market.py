from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


class TestMarketAPI:
    @pytest.mark.asyncio
    async def test_get_quote(self, async_client: AsyncClient, auth_headers):
        mock_data = {
            "symbol": "NIFTY",
            "last_price": 22350.75,
            "change": 125.50,
            "change_percentage": 0.56,
            "open": 22250.00,
            "high": 22400.00,
            "low": 22200.00,
            "close": 22225.25,
            "volume": 1250000,
            "timestamp": datetime.now().isoformat(),
        }

        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.get_quote = AsyncMock(return_value=mock_data)

            response = await async_client.get(
                "/api/v1/market/quote/NIFTY",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["symbol"] == "NIFTY"
            assert data["last_price"] == 22350.75

    @pytest.mark.asyncio
    async def test_get_candles(self, async_client: AsyncClient, auth_headers):
        mock_data = {
            "symbol": "NIFTY",
            "interval": "1d",
            "candles": [
                {"timestamp": "2024-01-01T00:00:00Z", "open": 22000.0, "high": 22100.0,
                 "low": 21900.0, "close": 22050.0, "volume": 100000},
                {"timestamp": "2024-01-02T00:00:00Z", "open": 22050.0, "high": 22150.0,
                 "low": 21950.0, "close": 22100.0, "volume": 110000},
            ],
        }

        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.get_candles = AsyncMock(return_value=mock_data)

            response = await async_client.get(
                "/api/v1/market/candles/NIFTY?interval=1d",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["symbol"] == "NIFTY"
            assert len(data["candles"]) == 2

    @pytest.mark.asyncio
    async def test_get_option_chain(self, async_client: AsyncClient, auth_headers):
        mock_data = {
            "symbol": "NIFTY",
            "underlying_price": 22350.75,
            "expiry_dates": ["2024-02-01T00:00:00Z"],
            "calls": [{"strike": 22000, "ltp": 150.0, "volume": 5000}],
            "puts": [{"strike": 22000, "ltp": 120.0, "volume": 4500}],
        }

        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.get_option_chain = AsyncMock(return_value=mock_data)

            response = await async_client.get(
                "/api/v1/market/option-chain/NIFTY",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["symbol"] == "NIFTY"
            assert len(data["calls"]) > 0

    @pytest.mark.asyncio
    async def test_get_market_depth(self, async_client: AsyncClient, auth_headers):
        mock_data = {
            "symbol": "NIFTY",
            "bids": [{"price": 22350.0, "quantity": 500}],
            "asks": [{"price": 22351.0, "quantity": 300}],
            "timestamp": datetime.now().isoformat(),
        }

        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.get_depth = AsyncMock(return_value=mock_data)

            response = await async_client.get(
                "/api/v1/market/depth/NIFTY",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 200
            data = response.json()
            assert "bids" in data
            assert "asks" in data

    @pytest.mark.asyncio
    async def test_get_indicator(self, async_client: AsyncClient, auth_headers):
        mock_data = {
            "symbol": "NIFTY",
            "indicator": "RSI",
            "interval": "1d",
            "values": [{"date": "2024-01-01", "value": 55.5}],
            "params": {"period": 14},
        }

        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.get_indicator = AsyncMock(return_value=mock_data)

            response = await async_client.get(
                "/api/v1/market/indicator/NIFTY?indicator=RSI&period=14",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["indicator"] == "RSI"
            assert len(data["values"]) > 0

    @pytest.mark.asyncio
    async def test_get_indicator_invalid(self, async_client: AsyncClient, auth_headers):
        response = await async_client.get(
            "/api/v1/market/indicator/NIFTY?indicator=INVALID&period=14",
            headers={"Authorization": auth_headers["Authorization"]},
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_search_symbols(self, async_client: AsyncClient, auth_headers):
        mock_data = [
            {"symbol": "NIFTY", "name": "Nifty 50 Index", "exchange": "NSE"},
            {"symbol": "NIFTYBANK", "name": "Nifty Bank Index", "exchange": "NSE"},
        ]

        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.search_symbols = AsyncMock(return_value=mock_data)

            response = await async_client.get(
                "/api/v1/market/search?q=NIFTY",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 2
            assert data[0]["symbol"] == "NIFTY"

    @pytest.mark.asyncio
    async def test_get_quote_not_found(self, async_client: AsyncClient, auth_headers):
        with patch("app.api.v1.endpoints.market.MarketService") as mock_service:
            instance = mock_service.return_value
            instance.get_quote = AsyncMock(side_effect=ValueError("Symbol not found"))

            response = await async_client.get(
                "/api/v1/market/quote/UNKNOWN",
                headers={"Authorization": auth_headers["Authorization"]},
            )
            assert response.status_code == 404
