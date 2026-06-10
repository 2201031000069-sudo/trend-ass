from datetime import datetime

from pydantic import BaseModel, Field


class QuoteRequest(BaseModel):
    symbol: str
    exchange: str | None = None


class QuoteResponse(BaseModel):
    symbol: str
    last_price: float
    change: float
    change_percentage: float
    open: float
    high: float
    low: float
    close: float
    volume: int
    timestamp: datetime


class CandleRequest(BaseModel):
    symbol: str
    exchange: str | None = None
    interval: str = "1d"
    from_date: datetime | None = None
    to_date: datetime | None = None


class CandleResponse(BaseModel):
    symbol: str
    interval: str
    candles: list[dict]


class OptionChainRequest(BaseModel):
    symbol: str
    exchange: str | None = None
    expiry_date: datetime | None = None


class OptionChainResponse(BaseModel):
    symbol: str
    underlying_price: float
    expiry_dates: list[datetime]
    calls: list[dict]
    puts: list[dict]


class MarketDepthRequest(BaseModel):
    symbol: str
    exchange: str | None = None


class MarketDepthResponse(BaseModel):
    symbol: str
    bids: list[dict]
    asks: list[dict]
    timestamp: datetime


class IndicatorRequest(BaseModel):
    symbol: str
    indicator: str = Field(description="Indicator type: SMA, EMA, RSI, MACD, BB")
    exchange: str | None = None
    interval: str = "1d"
    period: int = 14
    params: dict | None = None


class IndicatorResponse(BaseModel):
    symbol: str
    indicator: str
    interval: str
    values: list[dict]
    params: dict
