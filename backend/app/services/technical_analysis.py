from typing import Any

import numpy as np
import pandas as pd


class TechnicalAnalysis:

    @staticmethod
    def _validate_prices(prices: list[float], min_period: int = 1) -> np.ndarray:
        arr = np.asarray(prices, dtype=np.float64)
        if len(arr) < min_period:
            raise ValueError(
                f"Need at least {min_period} data points, got {len(arr)}"
            )
        if np.any(np.isnan(arr)):
            raise ValueError("Price data contains NaN values")
        return arr

    @staticmethod
    def calculate_rsi(prices: list[float], period: int = 14) -> float:
        arr = TechnicalAnalysis._validate_prices(prices, period + 1)
        deltas = np.diff(arr)
        gains = np.where(deltas > 0, deltas, 0.0)
        losses = np.where(deltas < 0, -deltas, 0.0)
        avg_gain = np.mean(gains[:period]) if len(gains) >= period else np.mean(gains)
        avg_loss = np.mean(losses[:period]) if len(losses) >= period else np.mean(losses)

        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        rsi = 100.0 - (100.0 / (1.0 + rs))
        return round(float(rsi), 4)

    @staticmethod
    def calculate_macd(prices: list[float]) -> dict[str, float]:
        arr = TechnicalAnalysis._validate_prices(prices, 26)
        ema12 = TechnicalAnalysis._ema_array(arr, 12)
        ema26 = TechnicalAnalysis._ema_array(arr, 26)
        macd_line = ema12[-1] - ema26[-1]

        macd_history = ema12 - ema26
        signal_line = TechnicalAnalysis._ema_array(macd_history, 9)[-1]

        histogram = macd_line - signal_line

        return {
            "macd": round(float(macd_line), 4),
            "signal": round(float(signal_line), 4),
            "histogram": round(float(histogram), 4),
        }

    @staticmethod
    def _ema_array(arr: np.ndarray, period: int) -> np.ndarray:
        result = np.empty_like(arr)
        multiplier = 2.0 / (period + 1)
        result[0] = arr[0]
        for i in range(1, len(arr)):
            result[i] = (arr[i] - result[i - 1]) * multiplier + result[i - 1]
        return result

    @staticmethod
    def calculate_ema(prices: list[float], period: int) -> list[float]:
        arr = TechnicalAnalysis._validate_prices(prices, period)
        result = TechnicalAnalysis._ema_array(arr, period)
        return [round(float(v), 4) for v in result]

    @staticmethod
    def calculate_sma(prices: list[float], period: int) -> list[float]:
        arr = TechnicalAnalysis._validate_prices(prices, period)
        series = pd.Series(arr)
        sma_series = series.rolling(window=period).mean()
        result = sma_series.replace({np.nan: None}).tolist()
        return [round(float(v), 4) if v is not None else None for v in result]

    @staticmethod
    def calculate_bollinger_bands(
        prices: list[float], period: int = 20, std_dev: float = 2.0
    ) -> dict[str, list[float | None]]:
        arr = TechnicalAnalysis._validate_prices(prices, period)
        series = pd.Series(arr)
        sma = series.rolling(window=period).mean()
        std = series.rolling(window=period).std(ddof=0)

        upper = sma + std_dev * std
        lower = sma - std_dev * std

        def _clean(s: pd.Series) -> list[float | None]:
            return [
                None if (v is None or (isinstance(v, float) and np.isnan(v))) else round(float(v), 4)
                for v in s
            ]

        return {
            "upper": _clean(upper),
            "middle": _clean(sma),
            "lower": _clean(lower),
        }

    @staticmethod
    def calculate_atr(
        high: list[float],
        low: list[float],
        close: list[float],
        period: int = 14,
    ) -> float:
        h = np.asarray(high, dtype=np.float64)
        l = np.asarray(low, dtype=np.float64)
        c = np.asarray(close, dtype=np.float64)
        if len(h) < period + 1 or len(l) < period + 1 or len(c) < period + 1:
            raise ValueError(
                f"Need at least {period + 1} data points for ATR"
            )

        prev_close = np.roll(c, 1)
        prev_close[0] = c[0]

        tr = np.maximum(
            h - l,
            np.maximum(
                np.abs(h - prev_close),
                np.abs(l - prev_close),
            ),
        )

        atr = np.mean(tr[1 : period + 1])
        for i in range(period + 1, len(tr)):
            atr = (atr * (period - 1) + tr[i]) / period

        return round(float(atr), 4)

    @staticmethod
    def calculate_supertrend(
        high: list[float],
        low: list[float],
        close: list[float],
        period: int = 10,
        multiplier: float = 3.0,
    ) -> dict[str, Any]:
        h = np.asarray(high, dtype=np.float64)
        l = np.asarray(low, dtype=np.float64)
        c = np.asarray(close, dtype=np.float64)

        if len(h) < period + 1:
            raise ValueError(f"Need at least {period + 1} data points")

        prev_close = np.roll(c, 1)
        prev_close[0] = c[0]

        tr = np.maximum(
            h - l,
            np.maximum(np.abs(h - prev_close), np.abs(l - prev_close)),
        )

        atr = np.empty_like(tr)
        atr[:period] = np.nan
        atr[period] = np.mean(tr[1 : period + 1])
        for i in range(period + 1, len(tr)):
            atr[i] = (atr[i - 1] * (period - 1) + tr[i]) / period

        hl_avg = (h + l) / 2.0
        basic_upper = hl_avg + multiplier * atr
        basic_lower = hl_avg - multiplier * atr

        final_upper = np.empty_like(tr)
        final_lower = np.empty_like(tr)
        supertrend = np.empty_like(tr)
        direction = np.empty(len(tr), dtype=object)

        final_upper[:] = np.nan
        final_lower[:] = np.nan
        supertrend[:] = np.nan
        direction[:] = None

        for i in range(period, len(tr)):
            if i == period:
                final_upper[i] = basic_upper[i]
                final_lower[i] = basic_lower[i]
            else:
                final_upper[i] = (
                    basic_upper[i]
                    if basic_upper[i] < final_upper[i - 1] or c[i - 1] > final_upper[i - 1]
                    else final_upper[i - 1]
                )
                final_lower[i] = (
                    basic_lower[i]
                    if basic_lower[i] > final_lower[i - 1] or c[i - 1] < final_lower[i - 1]
                    else final_lower[i - 1]
                )

            if i == period:
                supertrend[i] = final_upper[i]
                direction[i] = "down"
            else:
                if direction[i - 1] == "down":
                    supertrend[i] = (
                        final_lower[i] if c[i] > final_upper[i] else final_upper[i]
                    )
                    direction[i] = "up" if c[i] > final_upper[i] else "down"
                else:
                    supertrend[i] = (
                        final_upper[i] if c[i] < final_lower[i] else final_lower[i]
                    )
                    direction[i] = "down" if c[i] < final_lower[i] else "up"

        last_idx = len(tr) - 1
        return {
            "supertrend": round(float(supertrend[last_idx]), 4) if not np.isnan(supertrend[last_idx]) else None,
            "direction": direction[last_idx],
            "upper": round(float(final_upper[last_idx]), 4) if not np.isnan(final_upper[last_idx]) else None,
            "lower": round(float(final_lower[last_idx]), 4) if not np.isnan(final_lower[last_idx]) else None,
            "values": [round(float(v), 4) if not np.isnan(v) else None for v in supertrend],
        }

    @staticmethod
    def calculate_all(prices: dict[str, list[float]]) -> dict[str, Any]:
        required = {"close", "high", "low"}
        if not required.issubset(prices.keys()):
            missing = required - prices.keys()
            raise ValueError(f"Missing required price series: {missing}")

        close = prices["close"]
        high = prices.get("high", close)
        low = prices.get("low", close)

        result: dict[str, Any] = {}

        if len(close) >= 15:
            result["rsi"] = TechnicalAnalysis.calculate_rsi(close, 14)

        if len(close) >= 26:
            result["macd"] = TechnicalAnalysis.calculate_macd(close)

        if len(close) >= 20:
            result["bollinger_bands"] = TechnicalAnalysis.calculate_bollinger_bands(close, 20, 2.0)

        if len(close) >= 14:
            result["ema_9"] = TechnicalAnalysis.calculate_ema(close, 9)[-1]
            result["ema_21"] = TechnicalAnalysis.calculate_ema(close, 21)[-1]
            result["sma_20"] = TechnicalAnalysis.calculate_sma(close, 20)[-1]
            result["sma_50"] = TechnicalAnalysis.calculate_sma(close, 50)[-1] if len(close) >= 50 else None

        if len(high) >= 15 and len(low) >= 15 and len(close) >= 15:
            result["atr"] = TechnicalAnalysis.calculate_atr(high, low, close, 14)

        if len(high) >= 11 and len(low) >= 11 and len(close) >= 11:
            result["supertrend"] = TechnicalAnalysis.calculate_supertrend(high, low, close, 10, 3.0)

        return result
