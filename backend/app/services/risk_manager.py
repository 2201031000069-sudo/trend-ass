from typing import Any

import numpy as np


class RiskManager:

    @staticmethod
    def calculate_position_size(
        capital: float,
        risk_percent: float,
        entry_price: float,
        stop_loss: float,
    ) -> dict[str, Any]:
        if capital <= 0:
            raise ValueError("Capital must be positive")
        if not 0 < risk_percent <= 100:
            raise ValueError("Risk percent must be between 0 and 100")
        if entry_price <= 0:
            raise ValueError("Entry price must be positive")
        if stop_loss <= 0:
            raise ValueError("Stop loss must be positive")

        risk_amount = capital * (risk_percent / 100.0)
        price_risk = abs(entry_price - stop_loss)
        if price_risk == 0:
            raise ValueError("Entry price and stop loss cannot be equal")

        shares = risk_amount / price_risk
        position_value = shares * entry_price
        risk_percent_of_capital = (risk_amount / capital) * 100.0

        return {
            "shares": int(np.floor(shares)),
            "position_value": round(position_value, 2),
            "risk_amount": round(risk_amount, 2),
            "risk_percent": round(risk_percent_of_capital, 4),
            "entry_price": entry_price,
            "stop_loss": stop_loss,
        }

    @staticmethod
    def calculate_stop_loss(
        entry: float,
        atr: float,
        multiplier: float = 2.0,
        direction: str = "long",
    ) -> float:
        if entry <= 0:
            raise ValueError("Entry price must be positive")
        if atr <= 0:
            raise ValueError("ATR must be positive")
        if multiplier <= 0:
            raise ValueError("Multiplier must be positive")
        if direction not in ("long", "short"):
            raise ValueError("Direction must be 'long' or 'short'")

        stop_distance = atr * multiplier
        if direction == "long":
            stop_loss = entry - stop_distance
        else:
            stop_loss = entry + stop_distance

        return round(float(stop_loss), 2)

    @staticmethod
    def calculate_risk_reward(
        entry: float,
        target: float,
        stop: float,
    ) -> dict[str, float]:
        if entry <= 0 or target <= 0 or stop <= 0:
            raise ValueError("All prices must be positive")
        if entry == stop:
            raise ValueError("Entry and stop cannot be equal")

        risk = abs(entry - stop)
        reward = abs(target - entry)
        ratio = reward / risk if risk != 0 else 0.0

        return {
            "risk": round(risk, 2),
            "reward": round(reward, 2),
            "ratio": round(float(ratio), 4),
            "entry": entry,
            "target": target,
            "stop": stop,
        }

    @staticmethod
    def calculate_portfolio_beta(
        positions: list[dict[str, Any]],
        benchmark_returns: list[float],
    ) -> float:
        if not positions:
            raise ValueError("Positions list is empty")
        if len(benchmark_returns) < 2:
            raise ValueError("Need at least 2 benchmark return data points")

        weights = []
        position_returns_list = []
        total_value = sum(p.get("value", p.get("market_value", 0)) for p in positions)

        if total_value == 0:
            raise ValueError("Total portfolio value is zero")

        for pos in positions:
            ret = pos.get("returns")
            if ret is None:
                ret = pos.get("daily_returns", [])
            if isinstance(ret, list):
                if len(ret) != len(benchmark_returns):
                    raise ValueError(
                        "All position returns must have same length as benchmark returns"
                    )
                position_returns_list.append(np.asarray(ret, dtype=np.float64))
            else:
                raise ValueError("Each position must have a 'returns' list")

            weights.append(pos.get("value", pos.get("market_value", 0)) / total_value)

        weights_arr = np.asarray(weights, dtype=np.float64)
        benchmark_arr = np.asarray(benchmark_returns, dtype=np.float64)

        benchmark_var = np.var(benchmark_arr, ddof=1)
        if benchmark_var == 0:
            return 0.0

        portfolio_beta = 0.0
        for w, ret_arr in zip(weights_arr, position_returns_list):
            covariance = np.cov(ret_arr, benchmark_arr, ddof=1)[0, 1]
            beta = covariance / benchmark_var
            portfolio_beta += w * beta

        return round(float(portfolio_beta), 4)

    @staticmethod
    def calculate_var(
        returns: list[float],
        confidence: float = 0.95,
    ) -> float:
        if not 0 < confidence < 1:
            raise ValueError("Confidence must be between 0 and 1 exclusive")
        if len(returns) < 2:
            raise ValueError("Need at least 2 return data points")

        arr = np.asarray(returns, dtype=np.float64)
        if np.all(arr == 0):
            return 0.0

        mean = np.mean(arr)
        std = np.std(arr, ddof=1)
        from scipy.stats import norm as norm_dist

        var = mean - norm_dist.ppf(confidence) * std
        return round(float(var), 6)

    @staticmethod
    def calculate_sharpe_ratio(
        returns: list[float],
        risk_free_rate: float = 0.07,
    ) -> float:
        if len(returns) < 2:
            raise ValueError("Need at least 2 return data points")

        arr = np.asarray(returns, dtype=np.float64)
        excess_returns = arr - (risk_free_rate / 252.0)
        mean_excess = np.mean(excess_returns)
        std_excess = np.std(excess_returns, ddof=1)

        if std_excess == 0:
            return 0.0

        sharpe = (mean_excess / std_excess) * np.sqrt(252.0)
        return round(float(sharpe), 4)

    @staticmethod
    def calculate_max_drawdown(equity_curve: list[float]) -> dict[str, Any]:
        if len(equity_curve) < 2:
            raise ValueError("Need at least 2 equity curve data points")

        arr = np.asarray(equity_curve, dtype=np.float64)
        if np.any(arr <= 0):
            raise ValueError("Equity curve contains non-positive values")

        peak = np.maximum.accumulate(arr)
        drawdown = (arr - peak) / peak
        max_dd = np.min(drawdown)
        max_dd_idx = np.argmin(drawdown)
        peak_idx = np.argmax(peak[: max_dd_idx + 1])

        duration = max_dd_idx - peak_idx if max_dd_idx > peak_idx else 0

        return {
            "max_drawdown": round(float(abs(max_dd) * 100), 4),
            "max_drawdown_value": round(float(max_dd), 6),
            "peak_index": int(peak_idx),
            "trough_index": int(max_dd_idx),
            "duration_bars": int(duration),
            "peak_value": round(float(arr[peak_idx]), 2),
            "trough_value": round(float(arr[max_dd_idx]), 2),
        }

    @staticmethod
    def calculate_kelly_criterion(
        win_rate: float,
        avg_win: float,
        avg_loss: float,
    ) -> float:
        if not 0 < win_rate < 1:
            raise ValueError("Win rate must be between 0 and 1 exclusive")
        if avg_win <= 0:
            raise ValueError("Average win must be positive")
        if avg_loss >= 0:
            raise ValueError("Average loss must be negative")

        loss_rate = 1.0 - win_rate
        if loss_rate == 0:
            return 1.0

        w = win_rate
        r = abs(avg_win / abs(avg_loss))
        kelly = w - ((1.0 - w) / r)
        return round(float(kelly), 4)
