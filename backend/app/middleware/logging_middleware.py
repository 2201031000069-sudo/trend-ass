import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import Response
from loguru import logger
from starlette.middleware.base import RequestResponseEndpoint


async def logging_middleware(request: Request, call_next: RequestResponseEndpoint) -> Response:
    request_id = str(uuid4())
    start_time = time.perf_counter()

    request.state.request_id = request_id

    logger.info(f"--> {request.method} {request.url.path} [rid={request_id}]")

    response = await call_next(request)

    duration_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Request-ID"] = request_id

    logger.info(
        f"<-- {request.method} {request.url.path} "
        f"status={response.status_code} "
        f"duration={duration_ms:.1f}ms "
        f"[rid={request_id}]"
    )

    return response


def setup_logging_middleware(app: FastAPI) -> None:
    app.middleware("http")(logging_middleware)
