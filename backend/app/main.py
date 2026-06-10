from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from loguru import logger
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from redis.asyncio import Redis

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.dependencies import async_session_factory, engine, redis_client
from app.core.logging import configure_logging
from app.middleware.cors import setup_cors
from app.middleware.logging_middleware import setup_logging_middleware

settings = get_settings()


def create_application() -> FastAPI:
    configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        logger.info(f"Starting {settings.APP_NAME}...")

        global redis_client
        try:
            redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
            await redis_client.ping()
            app.state.redis = redis_client
            logger.info("Redis connected")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}")
            app.state.redis = None

        logger.info(f"{settings.APP_NAME} started successfully")
        yield

        logger.info("Shutting down...")
        if app.state.redis:
            await app.state.redis.close()
        await engine.dispose()
        logger.info("Connections closed")

    app = FastAPI(
        title=settings.APP_NAME,
        description="AI-powered agentic trading copilot API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    setup_cors(app)
    setup_logging_middleware(app)

    app.include_router(api_v1_router)

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.opt(exception=True).error(f"Unhandled error on {request.method} {request.url.path}: {exc}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "path": request.url.path},
        )

    @app.get("/metrics")
    async def metrics() -> JSONResponse:
        return JSONResponse(
            content=generate_latest().decode(),
            media_type=CONTENT_TYPE_LATEST,
        )

    @app.get("/", tags=["root"])
    async def root() -> dict:
        return {
            "name": settings.APP_NAME,
            "version": "1.0.0",
            "docs": "/docs" if settings.DEBUG else None,
            "health": "/api/v1/health",
        }

    return app


app = create_application()
