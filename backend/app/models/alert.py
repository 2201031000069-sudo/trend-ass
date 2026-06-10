import uuid
from datetime import datetime
import enum

from sqlalchemy import String, ForeignKey, Float, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, TimestampMixin, generate_uuid


class AlertType(str, enum.Enum):
    PRICE = "price"
    INDICATOR = "indicator"
    BREAKOUT = "breakout"


class AlertCondition(str, enum.Enum):
    ABOVE = "above"
    BELOW = "below"
    CROSSES = "crosses"
    CROSSES_ABOVE = "crosses_above"
    CROSSES_BELOW = "crosses_below"


class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=generate_uuid
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    alert_type: Mapped[AlertType] = mapped_column(
        SQLEnum(AlertType, name="alert_type"), nullable=False
    )
    condition: Mapped[AlertCondition] = mapped_column(
        SQLEnum(AlertCondition, name="alert_condition"), nullable=False
    )
    value: Mapped[float] = mapped_column(Float, nullable=False)
    indicator_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    triggered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="alerts")

    def __repr__(self) -> str:
        return f"<Alert {self.symbol} {self.alert_type} {self.condition} {self.value}>"
