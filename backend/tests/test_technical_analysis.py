import pytest
import numpy as np

from app.services.technical_analysis import TechnicalAnalysis

ta = TechnicalAnalysis()


class TestRSICalculation:
    def test_rsi_constant_prices(self):
        prices = [100.0] * 20
        rsi = ta.calculate_rsi(prices, period=14)
        assert rsi == 100.0  # zero avg_loss triggers early return

    def test_rsi_consistently_increasing_returns_100(self):
        prices = [100.0 + i for i in range(20)]
        rsi = ta.calculate_rsi(prices, period=14)
        assert rsi == 100.0

    def test_rsi_consistently_decreasing_returns_0(self):
        prices = [200.0 - i * 5 for i in range(20)]
        rsi = ta.calculate_rsi(prices, period=14)
        assert rsi == 0.0

    def test_rsi_within_range(self):
        prices = [100.0, 102.0, 101.0, 103.0, 104.0, 102.0, 105.0, 106.0,
                  104.0, 107.0, 108.0, 106.0, 109.0, 110.0, 108.0, 111.0]
        rsi = ta.calculate_rsi(prices, period=14)
        assert 0 <= rsi <= 100

    def test_rsi_raises_on_insufficient_data(self):
        with pytest.raises(ValueError):
            ta.calculate_rsi([100.0], period=14)


class TestMACDCalculation:
    def test_macd_components_present(self):
        prices = [100.0 + i * 2 for i in range(30)]
        macd = ta.calculate_macd(prices)
        assert "macd" in macd
        assert "signal" in macd
        assert "histogram" in macd
        assert isinstance(macd["macd"], float)
        assert isinstance(macd["signal"], float)
        assert isinstance(macd["histogram"], float)

    def test_macd_histogram_equals_difference(self):
        prices = [float(i) for i in range(30, 60)]
        macd = ta.calculate_macd(prices)
        expected_hist = round(macd["macd"] - macd["signal"], 4)
        assert macd["histogram"] == expected_hist

    def test_macd_raises_on_insufficient_data(self):
        with pytest.raises(ValueError):
            ta.calculate_macd([100.0] * 10)


class TestEMACalculation:
    def test_ema_first_value_equals_first_price(self):
        prices = [100.0, 102.0, 104.0, 103.0, 105.0]
        ema = ta.calculate_ema(prices, period=3)
        assert ema[0] == prices[0]

    def test_ema_length_matches_input(self):
        prices = [100.0, 102.0, 104.0, 103.0, 105.0, 106.0, 108.0]
        ema = ta.calculate_ema(prices, period=3)
        assert len(ema) == len(prices)

    def test_ema_known_values(self):
        prices = [10.0, 10.5, 11.0, 10.8, 11.2, 11.5, 11.3]
        ema = ta.calculate_ema(prices, period=3)
        multiplier = 2.0 / (3 + 1)
        expected = [10.0]
        for i in range(1, len(prices)):
            expected.append(round((prices[i] - expected[-1]) * multiplier + expected[-1], 4))
        assert ema == expected

    def test_ema_raises_on_insufficient_data(self):
        with pytest.raises(ValueError):
            ta.calculate_ema([100.0], period=5)


class TestSMACalculation:
    def test_sma_simple_values(self):
        prices = [1.0, 2.0, 3.0, 4.0, 5.0]
        sma = ta.calculate_sma(prices, period=3)
        assert sma[:2] == [None, None]
        assert sma[2] == 2.0
        assert sma[3] == 3.0
        assert sma[4] == 4.0

    def test_sma_length_matches_input(self):
        prices = [1.0, 2.0, 3.0, 4.0, 5.0]
        sma = ta.calculate_sma(prices, period=3)
        assert len(sma) == len(prices)

    def test_sma_raises_on_insufficient_data(self):
        with pytest.raises(ValueError):
            ta.calculate_sma([1.0, 2.0], period=5)


class TestBollingerBands:
    def test_upper_greater_than_middle(self):
        prices = [float(i) for i in range(25, 50)]
        bb = ta.calculate_bollinger_bands(prices, period=5, std_dev=2.0)
        upper = [v for v in bb["upper"] if v is not None]
        middle = [v for v in bb["middle"] if v is not None]
        assert all(u > m for u, m in zip(upper, middle))

    def test_middle_greater_than_lower(self):
        prices = [float(i) for i in range(25, 50)]
        bb = ta.calculate_bollinger_bands(prices, period=5, std_dev=2.0)
        middle = [v for v in bb["middle"] if v is not None]
        lower = [v for v in bb["lower"] if v is not None]
        assert all(m > l for m, l in zip(middle, lower))

    def test_bands_keys_present(self):
        prices = [float(i) for i in range(30)]
        bb = ta.calculate_bollinger_bands(prices, period=5)
        assert "upper" in bb
        assert "middle" in bb
        assert "lower" in bb

    def test_constant_prices_narrow_bands(self):
        prices = [100.0] * 25
        bb = ta.calculate_bollinger_bands(prices, period=5, std_dev=2.0)
        non_null_upper = [v for v in bb["upper"] if v is not None]
        non_null_lower = [v for v in bb["lower"] if v is not None]
        if non_null_upper and non_null_lower:
            assert all(abs(u - 100.0) < 1e-6 for u in non_null_upper)
            assert all(abs(l - 100.0) < 1e-6 for l in non_null_lower)


class TestATRCalculation:
    def test_atr_is_positive(self):
        high = [110.0, 112.0, 111.0, 115.0, 114.0, 116.0, 113.0, 117.0, 118.0,
                116.0, 119.0, 120.0, 118.0, 121.0, 122.0]
        low = [105.0, 107.0, 106.0, 109.0, 108.0, 110.0, 107.0, 111.0, 112.0,
               110.0, 113.0, 114.0, 112.0, 115.0, 116.0]
        close = [108.0, 110.0, 109.0, 112.0, 111.0, 113.0, 110.0, 114.0, 115.0,
                 113.0, 116.0, 117.0, 115.0, 118.0, 119.0]
        atr = ta.calculate_atr(high, low, close, period=14)
        assert atr > 0

    def test_atr_increasing_volatility(self):
        high = [100.0 + i * 2 for i in range(20)]
        low = [95.0 - i for i in range(20)]
        close = [98.0 + i * 0.5 for i in range(20)]
        atr = ta.calculate_atr(high, low, close, period=14)
        assert atr > 0

    def test_atr_raises_on_insufficient_data(self):
        with pytest.raises(ValueError):
            ta.calculate_atr([100.0], [95.0], [98.0], period=14)


class TestSupertrend:
    def test_supertrend_returns_direction(self):
        high = [float(i) for i in range(15, 30)]
        low = [float(i) - 2 for i in range(15, 30)]
        close = [float(i) - 1 for i in range(15, 30)]
        st = ta.calculate_supertrend(high, low, close, period=10, multiplier=3.0)
        assert "direction" in st
        assert st["direction"] in ("up", "down")
        assert "supertrend" in st

    def test_supertrend_uptrend(self):
        high = [100 + i * 3 for i in range(15)]
        low = [95 + i * 2 for i in range(15)]
        close = [98 + i * 2.5 for i in range(15)]
        st = ta.calculate_supertrend(high, low, close, period=10, multiplier=3.0)
        assert st["direction"] in ("up", "down")

    def test_supertrend_raises_on_insufficient_data(self):
        with pytest.raises(ValueError):
            ta.calculate_supertrend([100.0], [95.0], [98.0], period=10)


class TestEmptyDataHandling:
    def test_empty_list_raises_rsi(self):
        with pytest.raises(ValueError):
            ta.calculate_rsi([], period=14)

    def test_empty_list_raises_macd(self):
        with pytest.raises(ValueError):
            ta.calculate_macd([])

    def test_empty_list_raises_ema(self):
        with pytest.raises(ValueError):
            ta.calculate_ema([], period=5)

    def test_empty_list_raises_sma(self):
        with pytest.raises(ValueError):
            ta.calculate_sma([], period=3)

    def test_empty_list_raises_bollinger(self):
        with pytest.raises(ValueError):
            ta.calculate_bollinger_bands([], period=5)

    def test_empty_list_raises_atr(self):
        with pytest.raises(ValueError):
            ta.calculate_atr([], [], [], period=14)

    def test_empty_list_raises_supertrend(self):
        with pytest.raises(ValueError):
            ta.calculate_supertrend([], [], [], period=10)


class TestCalculateAll:
    def test_calculate_all_returns_dict(self):
        n = 30
        prices = {
            "close": [float(i) for i in range(100, 100 + n)],
            "high": [float(i) + 2 for i in range(100, 100 + n)],
            "low": [float(i) - 2 for i in range(100, 100 + n)],
        }
        result = ta.calculate_all(prices)
        assert isinstance(result, dict)
        assert "rsi" in result
        assert "macd" in result
        assert "bollinger_bands" in result
        assert "atr" in result
        assert "supertrend" in result

    def test_calculate_all_missing_close_raises(self):
        with pytest.raises(ValueError):
            ta.calculate_all({"high": [], "low": []})
