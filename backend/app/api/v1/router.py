from fastapi import APIRouter

from app.api.v1.endpoints import (
    alerts,
    auth,
    chat,
    documents,
    health,
    market,
    portfolio,
    trades,
    watchlist,
)

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth.router)
api_v1_router.include_router(chat.router)
api_v1_router.include_router(market.router)
api_v1_router.include_router(watchlist.router)
api_v1_router.include_router(portfolio.router)
api_v1_router.include_router(alerts.router)
api_v1_router.include_router(trades.router)
api_v1_router.include_router(documents.router)
api_v1_router.include_router(health.router)
