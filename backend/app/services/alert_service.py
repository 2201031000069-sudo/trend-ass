import json
from typing import Any

import numpy as np
from redis.asyncio import Redis

from app.core.config import get_settings

settings = get_settings()

CONDITION_OPERATORS = {
    "above": lambda v, t: v > t,
    "below": lambda v, t: v < t,
    "crossed_above": lambda v, t: v > t,
    "crossed_below": lambda v, t: v < t,
    "equals": lambda v, t: abs(v - t) < 1e-9,
    "gte": lambda v, t: v >= t,
    "lte": lambda v, t: v <= t,
}


class AlertService:

    @staticmethod
    def evaluate_price_alert(
        current_price: float, condition: str, value: float
    ) -> bool:
        op = CONDITION_OPERATORS.get(condition)
        if op is None:
            raise ValueError(f"Unknown condition: {condition}")
        return bool(op(current_price, value))

    @staticmethod
    def evaluate_indicator_alert(
        indicator_value: float, condition: str, value: float
    ) -> bool:
        op = CONDITION_OPERATORS.get(condition)
        if op is None:
            raise ValueError(f"Unknown condition: {condition}")
        return bool(op(indicator_value, value))

    @staticmethod
    def evaluate_breakout_alert(
        prices: list[float], value: float, condition: str
    ) -> bool:
        if len(prices) < 2:
            return False
        op = CONDITION_OPERATORS.get(condition)
        if op is None:
            raise ValueError(f"Unknown condition: {condition}")

        arr = np.asarray(prices, dtype=np.float64)
        current = arr[-1]
        previous = arr[-2]

        if condition in ("crossed_above", "crossed_below"):
            did_cross: bool
            if condition == "crossed_above":
                did_cross = bool(previous <= value and current > value)
            else:
                did_cross = bool(previous >= value and current < value)
            return did_cross

        return bool(op(current, value))

    async def check_alerts(
        self,
        symbol: str,
        current_data: dict[str, Any],
        alerts: list[dict[str, Any]],
        redis: Redis | None = None,
    ) -> list[dict[str, Any]]:
        return await self.evaluate_all(symbol, alerts, current_data, redis)

    async def evaluate_all(
        self,
        symbol: str,
        alerts: list[dict[str, Any]],
        market_data: dict[str, Any],
        redis: Redis | None = None,
    ) -> list[dict[str, Any]]:
        triggered: list[dict[str, Any]] = []
        current_price = market_data.get("price") or market_data.get("last_price") or market_data.get("ltp")

        for alert in alerts:
            alert_type = alert.get("type", "price")
            condition = alert.get("condition", "")
            value = alert.get("value", 0.0)
            is_triggered = False

            try:
                if alert_type == "price":
                    if current_price is not None:
                        is_triggered = self.evaluate_price_alert(
                            float(current_price), condition, float(value)
                        )
                elif alert_type == "indicator":
                    indicator_name = alert.get("indicator", "")
                    indicator_value = market_data.get(indicator_name) or market_data.get(
                        "indicators", {}
                    ).get(indicator_name)
                    if indicator_value is not None:
                        is_triggered = self.evaluate_indicator_alert(
                            float(indicator_value), condition, float(value)
                        )
                elif alert_type == "breakout":
                    prices = market_data.get("prices") or market_data.get("close_prices", [])
                    if isinstance(prices, list) and len(prices) >= 2:
                        is_triggered = self.evaluate_breakout_alert(
                            prices, float(value), condition
                        )
            except (ValueError, TypeError, KeyError):
                continue

            if is_triggered:
                triggered_alert = {
                    **alert,
                    "symbol": symbol,
                    "triggered_at": None,
                    "triggered": True,
                }
                triggered.append(triggered_alert)
                user_id = alert.get("user_id", "default")
                await self.trigger_notification(triggered_alert, user_id, redis)

        return triggered

    @staticmethod
    async def trigger_notification(
        alert: dict[str, Any],
        user_id: str,
        redis: Redis | None = None,
    ) -> None:
        if redis is None:
            return

        queue_key = f"alerts:queue:{user_id}"
        payload = json.dumps(
            {
                "user_id": user_id,
                "alert": alert,
                "type": alert.get("type", "price"),
                "symbol": alert.get("symbol", ""),
                "message": alert.get("message", f"Alert triggered: {alert.get('type')}"),
            },
            default=str,
        )
        await redis.lpush(queue_key, payload)
        await redis.publish("alerts:notifications", payload)
