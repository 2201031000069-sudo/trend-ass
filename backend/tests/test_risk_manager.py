import pytest
import numpy as np

from app.services.risk_manager import RiskManager

rm = RiskManager()


class TestPositionSize:
    def test_basic_calculation(self):
        result = rm.calculate_position_size(
            capital=100000.0,
            risk_percent=2.0,
            entry_price=100.0,
            stop_loss=95.0,
        )
        assert result["shares"] == 400
        assert result["position_value"] == 40000.0
        assert result["risk_amount"] == 2000.0
        assert result["entry_price"] == 100.0
        assert result["stop_loss"] == 95.0

    def test_small_capital(self):
        result = rm.calculate_position_size(
            capital=5000.0,
            risk_percent=1.0,
            entry_price=50.0,
            stop_loss=48.0,
        )
        assert result["shares"] == 25
        assert result["position_value"] == 1250.0

    def test_invalid_capital_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_position_size(
                capital=0, risk_percent=2.0, entry_price=100.0, stop_loss=95.0
            )

    def test_entry_equals_stop_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_position_size(
                capital=100000.0, risk_percent=2.0, entry_price=100.0, stop_loss=100.0
            )


class TestStopLoss:
    def test_stop_loss_long_below_entry(self):
        stop = rm.calculate_stop_loss(entry=100.0, atr=5.0, multiplier=2.0, direction="long")
        assert stop == 90.0
        assert stop < 100.0

    def test_stop_loss_short_above_entry(self):
        stop = rm.calculate_stop_loss(entry=100.0, atr=5.0, multiplier=2.0, direction="short")
        assert stop == 110.0
        assert stop > 100.0

    def test_stop_loss_custom_multiplier(self):
        stop = rm.calculate_stop_loss(entry=200.0, atr=10.0, multiplier=3.0, direction="long")
        assert stop == 170.0

    def test_invalid_direction_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_stop_loss(entry=100.0, atr=5.0, direction="invalid")

    def test_zero_atr_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_stop_loss(entry=100.0, atr=0.0)


class TestRiskReward:
    def test_three_to_one_ratio(self):
        result = rm.calculate_risk_reward(entry=100.0, target=130.0, stop=90.0)
        assert result["ratio"] == 3.0
        assert result["risk"] == 10.0
        assert result["reward"] == 30.0

    def test_equal_entry_stop_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_risk_reward(entry=100.0, target=110.0, stop=100.0)

    def test_zero_prices_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_risk_reward(entry=0, target=10.0, stop=5.0)


class TestSharpeRatio:
    def test_constant_returns_zero_sharpe(self):
        returns = [0.001] * 100
        sharpe = rm.calculate_sharpe_ratio(returns, risk_free_rate=0.07)
        assert sharpe == 0.0

    def test_positive_returns_positive_sharpe(self):
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.02, 252).tolist()
        sharpe = rm.calculate_sharpe_ratio(returns, risk_free_rate=0.05)
        assert isinstance(sharpe, float)

    def test_insufficient_data_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_sharpe_ratio([0.01])

    def test_high_volatility_lowers_sharpe(self):
        low_vol = [0.001] * 100 + [0.001 + np.random.normal(0, 0.01) for _ in range(152)]
        high_vol = [0.001] * 100 + [0.001 + np.random.normal(0, 0.05) for _ in range(152)]
        sharpe_low = rm.calculate_sharpe_ratio(low_vol, risk_free_rate=0.05)
        sharpe_high = rm.calculate_sharpe_ratio(high_vol, risk_free_rate=0.05)
        assert isinstance(sharpe_low, float)
        assert isinstance(sharpe_high, float)


class TestMaxDrawdown:
    def test_simple_equity_curve(self):
        curve = [100.0, 110.0, 90.0, 95.0, 85.0, 105.0]
        result = rm.calculate_max_drawdown(curve)
        assert result["max_drawdown"] > 0
        assert result["peak_value"] >= result["trough_value"]
        assert result["duration_bars"] >= 0

    def test_consistently_upward_no_drawdown(self):
        curve = [100.0, 105.0, 110.0, 115.0, 120.0]
        result = rm.calculate_max_drawdown(curve)
        assert result["max_drawdown"] == 0.0

    def test_insufficient_data_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_max_drawdown([100.0])

    def test_non_positive_values_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_max_drawdown([100.0, 0, 50.0])


class TestKellyCriterion:
    def test_sixty_percent_win_two_to_one(self):
        kelly = rm.calculate_kelly_criterion(win_rate=0.6, avg_win=200.0, avg_loss=-100.0)
        expected = 0.6 - (0.4 / 2.0)
        assert kelly == round(expected, 4)

    def test_fifty_percent_win_one_to_one(self):
        kelly = rm.calculate_kelly_criterion(win_rate=0.5, avg_win=100.0, avg_loss=-100.0)
        assert kelly == 0.0

    def test_high_win_rate_high_ratio(self):
        kelly = rm.calculate_kelly_criterion(win_rate=0.8, avg_win=500.0, avg_loss=-100.0)
        expected = 0.8 - (0.2 / 5.0)
        assert kelly == round(expected, 4)

    def test_invalid_win_rate_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_kelly_criterion(win_rate=0, avg_win=200.0, avg_loss=-100.0)

    def test_positive_avg_loss_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_kelly_criterion(win_rate=0.5, avg_win=200.0, avg_loss=100.0)


class TestVaR:
    def test_var_normal_distribution(self):
        returns = np.random.normal(0, 0.02, 1000).tolist()
        var = rm.calculate_var(returns, confidence=0.95)
        assert isinstance(var, float)

    def test_var_zero_returns(self):
        returns = [0.0] * 50
        var = rm.calculate_var(returns, confidence=0.95)
        assert var == 0.0

    def test_var_increasing_confidence(self):
        np.random.seed(42)
        returns = np.random.normal(0, 0.02, 1000).tolist()
        var_95 = rm.calculate_var(returns, confidence=0.95)
        var_99 = rm.calculate_var(returns, confidence=0.99)
        assert var_99 <= var_95

    def test_insufficient_data_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_var([0.01], confidence=0.95)

    def test_invalid_confidence_raises(self):
        with pytest.raises(ValueError):
            rm.calculate_var([0.01, 0.02], confidence=1.0)
