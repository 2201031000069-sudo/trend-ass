from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.alert import AlertType, AlertCondition


class AlertCreate(BaseModel):
    symbol: str
    alert_type: AlertType
    condition: AlertCondition
    value: float
    indicator_type: str | None = None


class AlertUpdate(BaseModel):
    value: float | None = None
    condition: AlertCondition | None = None
    is_active: bool | None = None
    indicator_type: str | None = None


class AlertResponse(BaseModel):
    id: UUID
    symbol: str
    alert_type: AlertType
    condition: AlertCondition
    value: float
    indicator_type: str | None = None
    is_active: bool
    triggered_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
