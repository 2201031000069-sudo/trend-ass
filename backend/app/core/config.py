from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent.parent.parent / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "Agentic Trading Copilot"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production-use-a-real-secret"

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/trading_copilot"
    REDIS_URL: str = "redis://localhost:6379/0"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    UPSTOX_API_KEY: str = ""
    UPSTOX_API_SECRET: str = ""
    UPSTOX_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/upstox/callback"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    VECTOR_DIMENSION: int = 1536
    MAX_CONNECTIONS: int = 20

    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    RATE_LIMIT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MAX_REQUESTS: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()
