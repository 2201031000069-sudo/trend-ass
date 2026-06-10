from typing import Any, Optional
from datetime import datetime

import numpy as np
import pandas as pd

from app.services.upstox import UpstoxClient
from app.services.technical_analysis import TechnicalAnalysis


class MarketService:
    def __init__(self, redis=None):
        self._upstox = UpstoxClient(redis)
        self._ta = TechnicalAnalysis()

    async def get_quote(self, symbol: str, exchange: Optional[str] = None) -> dict[str, Any]:
        return await self._upstox.get_quote(symbol)

    async def get_candles(self, symbol: str, interval: str = "1d",
                          from_date: Optional[datetime] = None,
                          to_date: Optional[datetime] = None,
                          exchange: Optional[str] = None) -> dict[str, Any]:
        from_date_str = from_date.isoformat() if from_date else None
        to_date_str = to_date.isoformat() if to_date else None
        candles = await self._upstox.get_candles(symbol, interval, from_date_str, to_date_str)
        return {"symbol": symbol, "interval": interval, "candles": candles}

    async def get_option_chain(self, symbol: str, expiry: Optional[datetime] = None,
                               exchange: Optional[str] = None) -> dict[str, Any]:
        expiry_str = expiry.isoformat() if expiry else None
        chain = await self._upstox.get_option_chain(symbol, expiry_str)
        return {"symbol": symbol, "option_chain": chain}

    async def get_depth(self, symbol: str, exchange: Optional[str] = None) -> dict[str, Any]:
        return await self._upstox.get_market_depth(symbol)

    async def get_indicator(self, symbol: str, indicator: str, interval: str = "1d",
                            period: int = 14, exchange: Optional[str] = None) -> dict[str, Any]:
        from_date = datetime.now() - pd.Timedelta(days=period * 3)
        candles = await self._upstox.get_candles(
            symbol, interval,
            from_date=from_date.isoformat(),
        )
        if not candles:
            return {"symbol": symbol, "indicator": indicator, "value": None, "error": "No candle data"}

        close_prices = np.array([c[4] for c in candles], dtype=float)
        indicator_upper = indicator.upper()

        if indicator_upper == "SMA":
            value = self._ta.calculate_sma(close_prices, period)
            return {"symbol": symbol, "indicator": "SMA", "period": period, "value": value.tolist() if value is not None else None}
        elif indicator_upper == "EMA":
            value = self._ta.calculate_ema(close_prices, period)
            return {"symbol": symbol, "indicator": "EMA", "period": period, "value": value.tolist() if value is not None else None}
        elif indicator_upper == "RSI":
            value = self._ta.calculate_rsi(close_prices, period)
            return {"symbol": symbol, "indicator": "RSI", "period": period, "value": value}
        elif indicator_upper == "MACD":
            value = self._ta.calculate_macd(close_prices)
            return {"symbol": symbol, "indicator": "MACD", "value": value}
        elif indicator_upper == "BB":
            value = self._ta.calculate_bollinger_bands(close_prices, period)
            return {"symbol": symbol, "indicator": "BB", "period": period, "value": value}
        return {"symbol": symbol, "indicator": indicator, "value": None, "error": f"Unknown indicator: {indicator}"}

    async def search_symbols(self, query: str, exchange: Optional[str] = None) -> list[dict[str, Any]]:
        return await self._upstox.search_symbols(query)
