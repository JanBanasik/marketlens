import numpy as np
import pytest
from marketlens.data.providers.mock import MockMarketDataProvider
from marketlens.insights.engine import InsightEngine
from marketlens.insights.models import InsightSeverity
from marketlens.insights.severity import severity_from_tail_percentile, severity_from_zscore


def test_severity_thresholds_are_stable() -> None:
    assert severity_from_zscore(4.0) == InsightSeverity.EXTREME
    assert severity_from_zscore(3.0) == InsightSeverity.HIGH
    assert severity_from_zscore(2.0) == InsightSeverity.NOTABLE
    assert severity_from_tail_percentile(0.5) == InsightSeverity.EXTREME
    assert severity_from_tail_percentile(2.5) == InsightSeverity.HIGH


@pytest.mark.asyncio
async def test_controlled_mock_triggers_all_ten_deterministic_rules() -> None:
    provider = MockMarketDataProvider()
    history = await provider.get_history("AAPL")
    benchmark = await provider.get_benchmark("SPY")
    response = InsightEngine().generate(history, benchmark)
    assert len(response.insights) == 10
    by_type = {insight.insight_type: insight for insight in response.insights}
    assert set(by_type) == {
        "abnormal_return",
        "volume_spike",
        "volatility_breakout",
        "distance_from_52_week_high",
        "drawdown",
        "momentum_regime",
        "moving_average_crossover",
        "rolling_beta_change",
        "rolling_correlation_change",
        "opening_gap",
    }
    assert float(by_type["volume_spike"].evidence["z_score"]) >= 4
    assert float(by_type["abnormal_return"].evidence["historical_percentile"]) <= 5
    assert abs(float(by_type["opening_gap"].evidence["gap_pct"])) >= 2
    assert all(insight.data_quality.value == "synthetic" for insight in response.insights)


@pytest.mark.asyncio
async def test_mock_provider_is_deterministic() -> None:
    first = await MockMarketDataProvider().get_history("MSFT")
    second = await MockMarketDataProvider().get_history("MSFT")
    np.testing.assert_allclose(
        [bar.close for bar in first.bars],
        [bar.close for bar in second.bars],
    )
