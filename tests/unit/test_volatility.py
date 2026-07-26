import numpy as np
import pytest
from marketlens.analytics.volatility import rolling_realized_volatility


def test_volatility_annualization() -> None:
    returns = [0.01, -0.01, 0.01, -0.01]
    result = rolling_realized_volatility(returns, window=4, annualization_factor=252)
    expected = np.std(returns, ddof=1) * np.sqrt(252)
    assert result[-1] == pytest.approx(expected)


def test_constant_price_return_series_has_zero_volatility() -> None:
    result = rolling_realized_volatility([0.0] * 25, window=20)
    assert result[-1] == 0
    assert np.all(np.isnan(result[:19]))
