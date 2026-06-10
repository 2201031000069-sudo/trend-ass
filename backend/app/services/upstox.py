import json
from typing import Any
from urllib.parse import urlencode

import httpx
from redis.asyncio import Redis
import logging

from tenacity import (
    AsyncRetrying,
    before_sleep_log,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import get_settings

settings = get_settings()

UPSTOX_BASE = "https://api.upstox.com/v2"
UPSTOX_LOGIN = "https://api.upstox.com/v2/login/authorization/dialog"
UPSTOX_TOKEN = "https://api.upstox.com/v2/login/authorization/token"


class UpstoxError(Exception):
    pass


class UpstoxRateLimitError(UpstoxError):
    pass


class UpstoxAuthError(UpstoxError):
    pass


class UpstoxClient:
    _instance = None

    def __new__(cls, *args: Any, **kwargs: Any) -> "UpstoxClient":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, redis_client: Redis | None = None) -> None:
        if hasattr(self, "_initialized") and self._initialized:
            return
        self._initialized = True
        self.api_key: str = settings.UPSTOX_API_KEY
        self.api_secret: str = settings.UPSTOX_API_SECRET
        self.redirect_uri: str = settings.UPSTOX_REDIRECT_URI
        self._http: httpx.AsyncClient = httpx.AsyncClient(
            base_url=UPSTOX_BASE,
            timeout=httpx.Timeout(15.0, connect=10.0),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )
        self._redis: Redis | None = redis_client

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        access_token: str | None = None,
    ) -> Any:
        _headers: dict[str, str] = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if access_token:
            _headers["Authorization"] = f"Bearer {access_token}"
        if headers:
            _headers.update(headers)

        async for attempt in AsyncRetrying(
            retry=retry_if_exception_type(
                (httpx.TimeoutException, httpx.NetworkError, UpstoxRateLimitError)
            ),
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=10),
            before_sleep=before_sleep_log(logging.getLogger("upstox"), logging.WARNING),
            reraise=True,
        ):
            with attempt:
                response = await self._http.request(
                    method, path, headers=_headers, params=params, json=data
                )
                if response.status_code == 429:
                    raise UpstoxRateLimitError("Rate limit hit")
                if response.status_code == 401:
                    raise UpstoxAuthError(response.text)
                if response.status_code >= 400:
                    detail = response.text
                    try:
                        body = response.json()
                        detail = body.get("message") or body.get("error") or detail
                    except Exception:
                        pass
                    raise UpstoxError(f"Upstox API error {response.status_code}: {detail}")
                return response.json()

    def get_login_url(self, state: str | None = None) -> str:
        params = {
            "client_id": self.api_key,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
        }
        if state:
            params["state"] = state
        return f"{UPSTOX_LOGIN}?{urlencode(params)}"

    async def get_access_token(self, auth_code: str) -> str:
        data = {
            "code": auth_code,
            "client_id": self.api_key,
            "client_secret": self.api_secret,
            "redirect_uri": self.redirect_uri,
            "grant_type": "authorization_code",
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        response = await self._http.post(
            UPSTOX_TOKEN, data=urlencode(data), headers=headers
        )
        if response.status_code >= 400:
            detail = response.text
            try:
                body = response.json()
                detail = body.get("message") or body.get("error") or detail
            except Exception:
                pass
            raise UpstoxAuthError(f"Token exchange failed: {detail}")
        result = response.json()
        token: str = result["access_token"]
        return token

    async def refresh_access_token(self, refresh_token: str) -> str:
        data = {
            "refresh_token": refresh_token,
            "client_id": self.api_key,
            "client_secret": self.api_secret,
            "grant_type": "refresh_token",
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        response = await self._http.post(
            UPSTOX_TOKEN, data=urlencode(data), headers=headers
        )
        if response.status_code >= 400:
            detail = response.text
            try:
                body = response.json()
                detail = body.get("message") or body.get("error") or detail
            except Exception:
                pass
            raise UpstoxAuthError(f"Token refresh failed: {detail}")
        result = response.json()
        return result["access_token"]

    async def get_quote(
        self, symbol: str, access_token: str | None = None
    ) -> dict[str, Any]:
        cache_key = f"upstox:quote:{symbol}"
        if self._redis:
            cached = await self._redis.get(cache_key)
            if cached:
                return json.loads(cached)

        result = await self._request(
            "GET",
            "/market-quote/quotes",
            params={"symbol": symbol},
            access_token=access_token,
        )
        data: dict[str, Any] = result

        if self._redis:
            await self._redis.setex(cache_key, 5, json.dumps(data))

        return data

    async def get_candles(
        self,
        symbol: str,
        interval: str = "1d",
        from_date: str | None = None,
        to_date: str | None = None,
        access_token: str | None = None,
    ) -> list[list[Any]]:
        params: dict[str, str] = {
            "symbol": symbol,
            "interval": interval,
        }
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date

        result = await self._request(
            "GET",
            "/historical-candle",
            params=params,
            access_token=access_token,
        )
        candles: list[list[Any]] = result.get("data", result.get("candles", []))
        return candles

    async def get_option_chain(
        self,
        symbol: str,
        expiry: str | None = None,
        access_token: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"symbol": symbol}
        if expiry:
            params["expiry"] = expiry

        result = await self._request(
            "GET",
            "/option-chain",
            params=params,
            access_token=access_token,
        )
        chain: list[dict[str, Any]] = result.get("data", result.get("option_chain", []))
        return chain

    async def get_market_depth(
        self, symbol: str, access_token: str | None = None
    ) -> dict[str, Any]:
        cache_key = f"upstox:depth:{symbol}"
        if self._redis:
            cached = await self._redis.get(cache_key)
            if cached:
                return json.loads(cached)

        result = await self._request(
            "GET",
            "/market-quote/depth",
            params={"symbol": symbol},
            access_token=access_token,
        )
        data: dict[str, Any] = result

        if self._redis:
            await self._redis.setex(cache_key, 5, json.dumps(data))

        return data

    async def get_index_data(
        self, index: str, access_token: str | None = None
    ) -> dict[str, Any]:
        cache_key = f"upstox:index:{index}"
        if self._redis:
            cached = await self._redis.get(cache_key)
            if cached:
                return json.loads(cached)

        result = await self._request(
            "GET",
            "/market-quote/quotes",
            params={"symbol": index},
            access_token=access_token,
        )
        data: dict[str, Any] = result

        if self._redis:
            await self._redis.setex(cache_key, 5, json.dumps(data))

        return data

    async def search_symbols(
        self, query: str, access_token: str | None = None
    ) -> list[dict[str, Any]]:
        cache_key = f"upstox:search:{query.lower()}"
        if self._redis:
            cached = await self._redis.get(cache_key)
            if cached:
                return json.loads(cached)

        result = await self._request(
            "GET",
            "/search",
            params={"q": query},
            access_token=access_token,
        )
        data: list[dict[str, Any]] = result.get("data", result.get("symbols", []))

        if self._redis:
            await self._redis.setex(cache_key, 300, json.dumps(data))

        return data

    async def get_ltp(
        self, symbol: str, access_token: str | None = None
    ) -> float:
        result = await self.get_quote(symbol, access_token=access_token)
        quote_data = result.get("data", result)
        if isinstance(quote_data, dict):
            first_key = next(iter(quote_data), None)
            if first_key:
                ltp = quote_data[first_key].get("last_price") or quote_data[first_key].get("ltp")
                if ltp is not None:
                    return float(ltp)
        if isinstance(quote_data, list) and len(quote_data) > 0:
            ltp = quote_data[0].get("last_price") or quote_data[0].get("ltp")
            if ltp is not None:
                return float(ltp)
        raise UpstoxError(f"Could not extract LTP for {symbol}")

    async def close(self) -> None:
        await self._http.aclose()
