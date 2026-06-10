import time
from collections.abc import Callable
from functools import wraps
from typing import Any

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from redis.asyncio import Redis

from app.core.config import get_settings

settings = get_settings()


class RedisRateLimiter:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def check_rate_limit(
        self,
        key: str,
        max_requests: int = 0,
        window_seconds: int = 0,
    ) -> bool:
        if max_requests == 0:
            max_requests = settings.RATE_LIMIT_MAX_REQUESTS
        if window_seconds == 0:
            window_seconds = settings.RATE_LIMIT_WINDOW_SECONDS

        now = int(time.time())
        window_key = f"ratelimit:{key}:{now // window_seconds}"

        current = await self.redis.get(window_key)
        if current is not None and int(current) >= max_requests:
            return False

        pipe = self.redis.pipeline()
        pipe.incr(window_key)
        pipe.expire(window_key, window_seconds + 1)
        await pipe.execute()
        return True

    async def get_remaining(self, key: str, window_seconds: int = 0) -> int:
        if window_seconds == 0:
            window_seconds = settings.RATE_LIMIT_WINDOW_SECONDS
        now = int(time.time())
        window_key = f"ratelimit:{key}:{now // window_seconds}"
        current = await self.redis.get(window_key)
        return max(0, settings.RATE_LIMIT_MAX_REQUESTS - (int(current) if current else 0))


def rate_limit(
    max_requests: int = 0,
    window_seconds: int = 0,
    key_prefix: str = "global",
) -> Callable:
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(request: Request, *args: Any, **kwargs: Any) -> Any:
            redis: Redis | None = request.app.state.redis
            if redis is None:
                return await func(request, *args, **kwargs)
            limiter = RedisRateLimiter(redis)

            client_ip = request.client.host if request.client else "unknown"
            route_key = request.url.path
            rate_key = f"{key_prefix}:{client_ip}:{route_key}"

            allowed = await limiter.check_rate_limit(rate_key, max_requests, window_seconds)
            if not allowed:
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Please try again later.",
                )

            return await func(request, *args, **kwargs)
        return wrapper
    return decorator
