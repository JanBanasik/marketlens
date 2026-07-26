import numpy as np
import pytest
from marketlens.analytics.drawdowns import drawdown_analysis, rolling_max_drawdown


def test_drawdown_metrics_and_duration() -> None:
    summary = drawdown_analysis([100, 120, 90, 96, 130, 117])
    assert summary.maximum == pytest.approx(-0.25)
    assert summary.current == pytest.approx(-0.10)
    assert summary.current_duration == 1
    assert summary.maximum_duration == 2
    assert np.all(summary.series <= 0)


def test_maximum_drawdown_is_never_positive() -> None:
    result = rolling_max_drawdown([1, 2, 3, 4, 5], window=3)
    assert np.all(result[np.isfinite(result)] <= 0)
