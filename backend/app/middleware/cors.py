from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings

settings = get_settings()


def setup_cors(app: FastAPI) -> None:
    if settings.DEBUG:
        origins = ["*"]
        allow_credentials = True
        allow_methods = ["*"]
        allow_headers = ["*"]
    else:
        origins = settings.CORS_ORIGINS
        allow_credentials = True
        allow_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
        allow_headers = [
            "Authorization",
            "Content-Type",
            "X-Request-ID",
            "X-Client-Version",
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_credentials,
        allow_methods=allow_methods,
        allow_headers=allow_headers,
    )
