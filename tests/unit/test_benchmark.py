import numpy as np
import pytest
from marketlens.analytics.beta import rolling_beta
from marketlens.analytics.correlation import rolling_correlation


def test_identical_nonconstant_returns_have_unit_beta_and_correlation() -> None:
    values = np.linspace(-0.03, 0.04, 100)
    assert rolling_beta(values, values, window=60)[-1] == pytest.approx(1.0)
    assert rolling_correlation(values, values, window=60)[-1] == pytest.approx(1.0)


def test_beta_uses_return_scale() -> None:
    benchmark = np.linspace(-0.02, 0.03, 80)
    asset = 2 * benchmark
    assert rolling_beta(asset, benchmark, 60)[-1] == pytest.approx(2.0)
    assert rolling_beta(asset, 2 * benchmark, 60)[-1] == pytest.approx(1.0)


def test_benchmark_series_must_be_aligned() -> None:
    with pytest.raises(ValueError, match="aligned"):
        rolling_correlation([0.1, 0.2], [0.1], 2)
