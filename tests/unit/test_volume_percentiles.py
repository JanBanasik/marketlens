import numpy as np
import pytest
from marketlens.analytics.percentiles import historical_percentile, rolling_zscore
from marketlens.analytics.volume import rolling_volume_zscore, volume_percentile


def test_volume_zscore_excludes_latest_from_baseline() -> None:
    baseline = np.arange(100.0, 160.0)
    values = np.append(baseline, np.mean(baseline) + 3 * np.std(baseline, ddof=1))
    assert rolling_volume_zscore(values, 60)[-1] == pytest.approx(3.0)
    assert volume_percentile(values, 60) > 99


def test_percentile_uses_midrank() -> None:
    assert historical_percentile(2.0, [1.0, 2.0, 3.0]) == pytest.approx(50.0)


def test_constant_rolling_zscore_is_zero() -> None:
    assert rolling_zscore([4.0] * 61, 60)[-1] == 0
