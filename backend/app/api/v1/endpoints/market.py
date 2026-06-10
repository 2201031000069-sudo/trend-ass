from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.dependencies import get_redis
from app.schemas.market import (
    CandleResponse,
    IndicatorResponse,
    MarketDepthResponse,
    OptionChainResponse,
    QuoteResponse,
)
from app.services.market_service import MarketService

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/quote/{symbol}", response_model=QuoteResponse)
async def get_quote(
    symbol: str,
    exchange: str | None = Query(None),
    redis=Depends(get_redis),
) -> QuoteResponse:
    service = MarketService(redis)
    try:
        return await service.get_quote(symbol, exchange)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/candles/{symbol}", response_model=CandleResponse)
async def get_candles(
    symbol: str,
    interval: str = Query("1d"),
    from_date: datetime | None = Query(None, alias="from"),
    to_date: datetime | None = Query(None, alias="to"),
    exchange: str | None = Query(None),
    redis=Depends(get_redis),
) -> CandleResponse:
    service = MarketService(redis)
    try:
        return await service.get_candles(symbol, interval, from_date, to_date, exchange)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/option-chain/{symbol}", response_model=OptionChainResponse)
async def get_option_chain(
    symbol: str,
    expiry: datetime | None = Query(None),
    exchange: str | None = Query(None),
    redis=Depends(get_redis),
) -> OptionChainResponse:
    service = MarketService(redis)
    try:
        return await service.get_option_chain(symbol, expiry, exchange)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/depth/{symbol}", response_model=MarketDepthResponse)
async def get_market_depth(
    symbol: str,
    exchange: str | None = Query(None),
    redis=Depends(get_redis),
) -> MarketDepthResponse:
    service = MarketService(redis)
    try:
        return await service.get_depth(symbol, exchange)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/indicator/{symbol}", response_model=IndicatorResponse)
async def get_indicator(
    symbol: str,
    indicator: str = Query(description="SMA, EMA, RSI, MACD, BB"),
    interval: str = Query("1d"),
    period: int = Query(14),
    exchange: str | None = Query(None),
    redis=Depends(get_redis),
) -> IndicatorResponse:
    valid_indicators = {"SMA", "EMA", "RSI", "MACD", "BB"}
    if indicator.upper() not in valid_indicators:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid indicator. Must be one of: {', '.join(valid_indicators)}",
        )

    service = MarketService(redis)
    try:
        return await service.get_indicator(symbol, indicator.upper(), interval, period, exchange)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/search")
async def search_symbols(
    q: str = Query(..., min_length=1, max_length=100),
    exchange: str | None = Query(None),
    redis=Depends(get_redis),
) -> list[dict]:
    service = MarketService(redis)
    return await service.search_symbols(q, exchange)
