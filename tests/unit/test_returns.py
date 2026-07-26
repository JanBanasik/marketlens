import numpy as np
import pytest
from marketlens.analytics.returns import (
    benchmark_relative_returns,
    cumulative_returns,
    log_returns,
    simple_returns,
)
from marketlens.common.errors import InsufficientDataError


def test_return_calculations() -> None:
    prices = [100.0, 110.0, 99.0]
    simple = simple_returns(prices)
    assert np.isnan(simple[0])
    assert simple[1:] == pytest.approx([0.1, -0.1])
    assert log_returns(prices)[1:] == pytest.approx(np.log([1.1, 0.9]))
    assert cumulative_returns(simple)[-1] == pytest.approx(-0.01)


def test_benchmark_relative_return() -> None:
    result = benchmark_relative_returns([np.nan, 0.10], [np.nan, 0.05])
    assert result[-1] == pytest.approx(1.10 / 1.05 - 1)


def test_constant_price_series_has_zero_returns() -> None:
    assert simple_returns([5.0] * 20)[1:] == pytest.approx(np.zeros(19))


def test_insufficient_prices_raise_domain_error() -> None:
    with pytest.raises(InsufficientDataError):
        simple_returns([1.0])
