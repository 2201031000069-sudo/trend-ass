from datetime import datetime, timezone
from typing import Any

import numpy as np


class PortfolioService:

    @staticmethod
    def calculate_pnl(positions: list[dict[str, Any]]) -> dict[str, Any]:
        if not positions:
            return {
                "total_pnl": 0.0,
                "unrealized_pnl": 0.0,
                "realized_pnl": 0.0,
                "pnl_percent": 0.0,
                "positions": [],
            }

        total_pnl = 0.0
        total_unrealized = 0.0
        total_realized = 0.0
        total_cost = 0.0
        enriched: list[dict[str, Any]] = []

        for pos in positions:
            quantity = pos.get("quantity", 0)
            entry_price = pos.get("entry_price", 0.0)
            current_price = pos.get("current_price", entry_price)
            realized = pos.get("realized_pnl", 0.0)

            position_value = quantity * entry_price
            current_value = quantity * current_price
            unrealized = current_value - position_value
            pnl = unrealized + realized
            cost = position_value

            total_pnl += pnl
            total_unrealized += unrealized
            total_realized += realized
            total_cost += cost

            enriched.append(
                {
                    **pos,
                    "unrealized_pnl": round(unrealized, 2),
                    "pnl": round(pnl, 2),
                    "pnl_percent": round((pnl / cost * 100.0), 4) if cost != 0 else 0.0,
                }
            )

        pnl_percent = (total_pnl / total_cost * 100.0) if total_cost != 0 else 0.0

        return {
            "total_pnl": round(total_pnl, 2),
            "unrealized_pnl": round(total_unrealized, 2),
            "realized_pnl": round(total_realized, 2),
            "pnl_percent": round(pnl_percent, 4),
            "total_cost": round(total_cost, 2),
            "positions": enriched,
        }

    @staticmethod
    def calculate_returns(equity_curve: list[float]) -> list[float]:
        if len(equity_curve) < 2:
            return []

        arr = np.asarray(equity_curve, dtype=np.float64)
        returns = np.diff(arr) / arr[:-1]
        return [round(float(r), 6) for r in returns]

    @staticmethod
    def calculate_volatility(returns: list[float]) -> float:
        if len(returns) < 2:
            return 0.0

        arr = np.asarray(returns, dtype=np.float64)
        daily_vol = np.std(arr, ddof=1)
        annualized_vol = daily_vol * np.sqrt(252.0)
        return round(float(annualized_vol), 6)

    @staticmethod
    def calculate_exposure(positions: list[dict[str, Any]]) -> dict[str, Any]:
        if not positions:
            return {
                "total_exposure": 0.0,
                "long_exposure": 0.0,
                "short_exposure": 0.0,
                "net_exposure": 0.0,
                "gross_exposure": 0.0,
                "exposure_percent": 0.0,
            }

        total_value = sum(
            p.get("value", p.get("market_value", 0)) for p in positions
        )
        long_exposure = 0.0
        short_exposure = 0.0

        for pos in positions:
            quantity = pos.get("quantity", 0)
            current_price = pos.get("current_price", pos.get("entry_price", 0))
            exposure = abs(quantity * current_price)
            direction = pos.get("direction", "long")

            if direction == "long":
                long_exposure += exposure
            else:
                short_exposure += exposure

        net_exposure = long_exposure - short_exposure
        gross_exposure = long_exposure + short_exposure
        total_capital = positions[0].get("total_capital", total_value)

        return {
            "total_exposure": round(gross_exposure, 2),
            "long_exposure": round(long_exposure, 2),
            "short_exposure": round(short_exposure, 2),
            "net_exposure": round(net_exposure, 2),
            "gross_exposure": round(gross_exposure, 2),
            "exposure_percent": round(
                (gross_exposure / total_capital * 100.0) if total_capital != 0 else 0.0, 4
            ),
        }

    @staticmethod
    def calculate_concentration(positions: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not positions:
            return []

        total_value = sum(
            p.get("value", p.get("market_value", 0)) for p in positions
        )
        if total_value == 0:
            return [{"symbol": p.get("symbol", "UNKNOWN"), "weight": 0.0} for p in positions]

        concentrations: list[dict[str, Any]] = []
        for pos in positions:
            val = pos.get("value", pos.get("market_value", 0))
            weight = (val / total_value) * 100.0
            concentrations.append(
                {
                    "symbol": pos.get("symbol", "UNKNOWN"),
                    "value": round(val, 2),
                    "weight": round(float(weight), 4),
                    "direction": pos.get("direction", "long"),
                }
            )

        concentrations.sort(key=lambda x: x["weight"], reverse=True)
        return concentrations

    @staticmethod
    def generate_portfolio_report(
        portfolio_id: str,
        positions: list[dict[str, Any]],
        trades: list[dict[str, Any]],
    ) -> dict[str, Any]:
        pnl = PortfolioService.calculate_pnl(positions)
        exposure = PortfolioService.calculate_exposure(positions)
        concentration = PortfolioService.calculate_concentration(positions)

        trade_count = len(trades)
        winning_trades = [t for t in trades if t.get("pnl", 0) > 0]
        losing_trades = [t for t in trades if t.get("pnl", 0) <= 0]
        win_rate = len(winning_trades) / trade_count if trade_count > 0 else 0.0

        gross_profit = sum(t.get("pnl", 0) for t in winning_trades)
        gross_loss = abs(sum(t.get("pnl", 0) for t in losing_trades))
        profit_factor = gross_profit / gross_loss if gross_loss != 0 else float("inf")

        avg_win = gross_profit / len(winning_trades) if winning_trades else 0.0
        avg_loss = gross_loss / len(losing_trades) if losing_trades else 0.0

        return {
            "portfolio_id": portfolio_id,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total_positions": len(positions),
                "total_trades": trade_count,
                "win_rate": round(float(win_rate), 4),
                "profit_factor": round(float(profit_factor), 4),
                "avg_win": round(avg_win, 2),
                "avg_loss": round(avg_loss, 2),
            },
            "pnl": pnl,
            "exposure": exposure,
            "concentration": concentration,
        }

    @staticmethod
    def calculate_performance_metrics(
        portfolio_id: str,
        positions: list[dict[str, Any]] | None = None,
        trades: list[dict[str, Any]] | None = None,
        equity_curve: list[float] | None = None,
        returns: list[float] | None = None,
    ) -> dict[str, Any]:
        metrics: dict[str, Any] = {
            "portfolio_id": portfolio_id,
            "calculated_at": datetime.now(timezone.utc).isoformat(),
        }

        if returns is not None:
            if len(returns) >= 2:
                from app.services.risk_manager import RiskManager

                metrics["sharpe_ratio"] = RiskManager.calculate_sharpe_ratio(returns)
                metrics["volatility"] = PortfolioService.calculate_volatility(returns)
                metrics["var_95"] = RiskManager.calculate_var(returns, 0.95)
                metrics["var_99"] = RiskManager.calculate_var(returns, 0.99)

        if equity_curve is not None:
            if len(equity_curve) >= 2:
                from app.services.risk_manager import RiskManager

                dd = RiskManager.calculate_max_drawdown(equity_curve)
                metrics["max_drawdown"] = dd["max_drawdown"]
                metrics["max_drawdown_value"] = dd["max_drawdown_value"]
                metrics["drawdown_duration"] = dd["duration_bars"]

        if positions:
            pnl_data = PortfolioService.calculate_pnl(positions)
            metrics["pnl"] = pnl_data["total_pnl"]
            metrics["pnl_percent"] = pnl_data["pnl_percent"]

        if trades:
            trade_count = len(trades)
            winning = [t for t in trades if t.get("pnl", 0) > 0]
            losing = [t for t in trades if t.get("pnl", 0) <= 0]
            win_rate = len(winning) / trade_count if trade_count > 0 else 0.0
            gross_profit = sum(t.get("pnl", 0) for t in winning)
            gross_loss = abs(sum(t.get("pnl", 0) for t in losing))
            profit_factor = gross_profit / gross_loss if gross_loss != 0 else float("inf")
            avg_win = gross_profit / len(winning) if winning else 0.0
            avg_loss = gross_loss / len(losing) if losing else 0.0

            metrics["win_rate"] = round(float(win_rate), 4)
            metrics["profit_factor"] = round(float(profit_factor), 4)
            metrics["avg_win"] = round(avg_win, 2)
            metrics["avg_loss"] = round(avg_loss, 2)
            metrics["total_trades"] = trade_count

            if avg_loss != 0 and win_rate > 0:
                from app.services.risk_manager import RiskManager

                metrics["kelly_criterion"] = RiskManager.calculate_kelly_criterion(
                    win_rate, avg_win, avg_loss
                )

        return metrics
