from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class PortfolioCreate(BaseModel):
    name: str


class PortfolioUpdate(BaseModel):
    name: str | None = None


class PositionResponse(BaseModel):
    id: UUID
    symbol: str
    quantity: int
    avg_price: float
    current_price: float
    pnl: float
    pnl_percentage: float
    created_at: datetime

    model_config = {"from_attributes": True}


class PortfolioResponse(BaseModel):
    id: UUID
    name: str
    total_invested: float
    current_value: float
    pnl: float
    created_at: datetime
    positions: list[PositionResponse] = []

    model_config = {"from_attributes": True}


class PortfolioListResponse(BaseModel):
    portfolios: list[PortfolioResponse]
