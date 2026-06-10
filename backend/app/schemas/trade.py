from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.portfolio import TradeType


class TradeCreate(BaseModel):
    portfolio_id: UUID
    symbol: str
    trade_type: TradeType
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    fees: float | None = 0.0
    notes: str | None = None
    trade_date: datetime | None = None


class TradeResponse(BaseModel):
    id: UUID
    portfolio_id: UUID
    symbol: str
    trade_type: TradeType
    quantity: int
    price: float
    total: float
    fees: float | None = None
    notes: str | None = None
    trade_date: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class TradeListResponse(BaseModel):
    trades: list[TradeResponse]
    total: int
