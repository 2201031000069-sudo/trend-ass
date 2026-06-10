from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class WatchlistItemCreate(BaseModel):
    symbol: str
    exchange: str | None = None
    notes: str | None = None


class WatchlistItemResponse(BaseModel):
    id: UUID
    symbol: str
    exchange: str | None = None
    notes: str | None = None
    added_at: datetime

    model_config = {"from_attributes": True}


class WatchlistCreate(BaseModel):
    name: str
    description: str | None = None
    is_default: bool = False


class WatchlistUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_default: bool | None = None


class WatchlistResponse(BaseModel):
    id: UUID
    name: str
    description: str | None = None
    is_default: bool
    created_at: datetime
    items: list[WatchlistItemResponse] = []

    model_config = {"from_attributes": True}
