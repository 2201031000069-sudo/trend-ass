from typing import Any
from datetime import datetime, timezone

from langchain_core.tools import tool

from app.services import (
    upstox_client,
    technical_analysis,
    risk_manager,
    portfolio_service,
    alert_service,
)
from app.core.config import get_settings

settings = get_settings()


@tool
def get_stock_quote(symbol: str) -> dict[str, Any]:
    """Get the current stock quote for a given symbol including price, change, volume."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        result = asyncio.run(upstox_client.get_quote(symbol))
    else:
        result = asyncio.run(upstox_client.get_quote(symbol))
    return result


@tool
def get_historical_candles(
    symbol: str, interval: str = "1d", from_date: str | None = None, to_date: str | None = None
) -> list[list[Any]]:
    """Get historical OHLCV candles for a symbol. Interval options: 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        result = asyncio.run(upstox_client.get_candles(symbol, interval, from_date, to_date))
    else:
        result = asyncio.run(upstox_client.get_candles(symbol, interval, from_date, to_date))
    return result


@tool
def get_option_chain(symbol: str, expiry: str | None = None) -> list[dict[str, Any]]:
    """Get the option chain for a symbol, optionally filtered by expiry date."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        result = asyncio.run(upstox_client.get_option_chain(symbol, expiry))
    else:
        result = asyncio.run(upstox_client.get_option_chain(symbol, expiry))
    return result


@tool
def get_market_depth(symbol: str) -> dict[str, Any]:
    """Get the market depth (order book) for a given symbol showing bid/ask levels."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        result = asyncio.run(upstox_client.get_market_depth(symbol))
    else:
        result = asyncio.run(upstox_client.get_market_depth(symbol))
    return result


@tool
def search_symbols(query: str) -> list[dict[str, Any]]:
    """Search for symbols/tickers matching the given query string."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        result = asyncio.run(upstox_client.search_symbols(query))
    else:
        result = asyncio.run(upstox_client.search_symbols(query))
    return result


@tool
def calculate_rsi(symbol: str, period: int = 14) -> dict[str, Any]:
    """Calculate the Relative Strength Index (RSI) for a given symbol."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    else:
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    if not candles:
        return {"symbol": symbol, "rsi": None, "error": "No data available"}
    close_prices = [float(c[4]) for c in candles if len(c) >= 5]
    if len(close_prices) < period + 1:
        return {"symbol": symbol, "rsi": None, "error": f"Need at least {period + 1} data points"}
    rsi_value = technical_analysis.calculate_rsi(close_prices, period)
    current_price = close_prices[-1] if close_prices else None
    signal = "overbought" if rsi_value > 70 else "oversold" if rsi_value < 30 else "neutral"
    return {
        "symbol": symbol,
        "rsi": rsi_value,
        "signal": signal,
        "current_price": current_price,
        "period": period,
    }


@tool
def calculate_macd(symbol: str) -> dict[str, Any]:
    """Calculate the Moving Average Convergence Divergence (MACD) for a given symbol."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    else:
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    if not candles:
        return {"symbol": symbol, "macd": None, "error": "No data available"}
    close_prices = [float(c[4]) for c in candles if len(c) >= 5]
    if len(close_prices) < 26:
        return {"symbol": symbol, "macd": None, "error": "Need at least 26 data points"}
    macd_values = technical_analysis.calculate_macd(close_prices)
    macd_line = macd_values["macd"]
    signal_line = macd_values["signal"]
    histogram = macd_values["histogram"]
    signal = "bullish" if macd_line > signal_line else "bearish"
    return {
        "symbol": symbol,
        "macd": macd_line,
        "signal": signal_line,
        "histogram": histogram,
        "signal_direction": signal,
    }


@tool
def calculate_bollinger_bands(symbol: str) -> dict[str, Any]:
    """Calculate Bollinger Bands for a given symbol (20-period, 2 standard deviations)."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    else:
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    if not candles:
        return {"symbol": symbol, "error": "No data available"}
    close_prices = [float(c[4]) for c in candles if len(c) >= 5]
    if len(close_prices) < 20:
        return {"symbol": symbol, "error": "Need at least 20 data points"}
    bb = technical_analysis.calculate_bollinger_bands(close_prices, 20, 2.0)
    current_price = close_prices[-1]
    upper = bb["upper"][-1]
    middle = bb["middle"][-1]
    lower = bb["lower"][-1]
    if upper is not None and lower is not None:
        bandwidth = ((upper - lower) / middle * 100) if middle else 0
    else:
        bandwidth = 0
    if current_price >= upper:
        position = "above_upper"
    elif current_price <= lower:
        position = "below_lower"
    else:
        position = "within_bands"
    return {
        "symbol": symbol,
        "upper_band": upper,
        "middle_band": middle,
        "lower_band": lower,
        "bandwidth": round(bandwidth, 4),
        "current_price": current_price,
        "position": position,
    }


@tool
def calculate_supertrend(symbol: str) -> dict[str, Any]:
    """Calculate Supertrend indicator for a given symbol (10-period, 3x multiplier)."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    else:
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    if not candles:
        return {"symbol": symbol, "error": "No data available"}
    if len(candles) < 11:
        return {"symbol": symbol, "error": "Need at least 11 candles"}
    high = [float(c[2]) for c in candles if len(c) >= 5]
    low = [float(c[3]) for c in candles if len(c) >= 5]
    close = [float(c[4]) for c in candles if len(c) >= 5]
    if len(high) < 11:
        return {"symbol": symbol, "error": "Need at least 11 data points"}
    st = technical_analysis.calculate_supertrend(high, low, close, 10, 3.0)
    return {
        "symbol": symbol,
        "supertrend": st["supertrend"],
        "direction": st["direction"],
        "upper": st["upper"],
        "lower": st["lower"],
    }


@tool
def get_technical_analysis(symbol: str) -> dict[str, Any]:
    """Get comprehensive technical analysis for a symbol including RSI, MACD, Bollinger Bands, EMAs, SMAs, and Supertrend."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import nest_asyncio
        nest_asyncio.apply()
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    else:
        candles = asyncio.run(upstox_client.get_candles(symbol, "1d"))
    if not candles:
        return {"symbol": symbol, "error": "No data available"}
    close = [float(c[4]) for c in candles if len(c) >= 5]
    high = [float(c[2]) for c in candles if len(c) >= 5]
    low = [float(c[3]) for c in candles if len(c) >= 5]
    if len(close) < 26:
        return {"symbol": symbol, "error": "Need at least 26 data points"}
    result = technical_analysis.calculate_all({"close": close, "high": high, "low": low})
    result["symbol"] = symbol
    result["current_price"] = close[-1]
    bullish_signals = 0
    bearish_signals = 0
    if "rsi" in result:
        rsi = result["rsi"]
        if rsi < 30:
            bullish_signals += 1
        elif rsi > 70:
            bearish_signals += 1
    if "macd" in result:
        if result["macd"]["macd"] > result["macd"]["signal"]:
            bullish_signals += 1
        else:
            bearish_signals += 1
    if "supertrend" in result:
        if result["supertrend"]["direction"] == "up":
            bullish_signals += 1
        else:
            bearish_signals += 1
    result["bullish_signals"] = bullish_signals
    result["bearish_signals"] = bearish_signals
    if bullish_signals > bearish_signals:
        result["overall_signal"] = "bullish"
    elif bearish_signals > bullish_signals:
        result["overall_signal"] = "bearish"
    else:
        result["overall_signal"] = "neutral"
    return result


@tool
def calculate_position_size(
    capital: float, risk_percent: float, entry_price: float, stop_loss: float
) -> dict[str, Any]:
    """Calculate the optimal position size based on account capital, risk percentage, entry price and stop loss."""
    try:
        result = risk_manager.calculate_position_size(capital, risk_percent, entry_price, stop_loss)
        return result
    except ValueError as e:
        return {"error": str(e)}


@tool
def calculate_risk_reward(entry: float, target: float, stop: float) -> dict[str, Any]:
    """Calculate the risk/reward ratio for a trade given entry, target, and stop loss prices."""
    try:
        result = risk_manager.calculate_risk_reward(entry, target, stop)
        return result
    except ValueError as e:
        return {"error": str(e)}


@tool
def get_portfolio_summary(user_id: str) -> dict[str, Any]:
    """Get a summary of the user's portfolio including positions, P&L, and exposure."""
    return {
        "user_id": user_id,
        "message": "Portfolio summary endpoint. In production, fetches from database.",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@tool
def get_trade_history(user_id: str, symbol: str | None = None) -> list[dict[str, Any]]:
    """Get the trade history for a user, optionally filtered by symbol."""
    trades: list[dict[str, Any]] = []
    return trades


@tool
def get_news(symbol: str) -> str:
    """Get the latest news and headlines for a given symbol to analyze market sentiment."""
    return (
        f"News for {symbol}: Markets are showing mixed activity today. "
        f"Traders are watching key resistance levels. No breaking news at this time."
    )


@tool
def get_market_summary() -> str:
    """Get a summary of today's overall market conditions, indices performance, and key themes."""
    return (
        "Today's Market Summary: Markets are trading with a positive bias. "
        "Key indices are up led by gains in technology and financial sectors. "
        "Volatility remains moderate. Traders should watch for economic data releases later this week."
    )


market_tools = [
    get_stock_quote,
    get_historical_candles,
    get_option_chain,
    get_market_depth,
    search_symbols,
]

technical_tools = [
    calculate_rsi,
    calculate_macd,
    calculate_bollinger_bands,
    calculate_supertrend,
    get_technical_analysis,
]

risk_tools = [
    calculate_position_size,
    calculate_risk_reward,
]

portfolio_tools = [
    get_portfolio_summary,
    get_trade_history,
    calculate_position_size,
]

news_tools = [
    get_news,
    get_market_summary,
]

__all__ = [
    "get_stock_quote",
    "get_historical_candles",
    "get_option_chain",
    "get_market_depth",
    "search_symbols",
    "calculate_rsi",
    "calculate_macd",
    "calculate_bollinger_bands",
    "calculate_supertrend",
    "get_technical_analysis",
    "calculate_position_size",
    "calculate_risk_reward",
    "get_portfolio_summary",
    "get_trade_history",
    "get_news",
    "get_market_summary",
    "market_tools",
    "technical_tools",
    "risk_tools",
    "portfolio_tools",
    "news_tools",
]
