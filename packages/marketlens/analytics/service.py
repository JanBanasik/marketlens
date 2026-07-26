from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from marketlens.analytics.beta import rolling_beta
from marketlens.analytics.correlation import rolling_correlation
from marketlens.analytics.drawdowns import drawdown_analysis
from marketlens.analytics.models import AnalyticsSnapshot, TimeSeriesPoint
from marketlens.analytics.momentum import momentum_snapshot
from marketlens.analytics.percentiles import empirical_exceedance_frequency, historical_percentile
from marketlens.analytics.returns import benchmark_relative_returns, simple_returns
from marketlens.analytics.volatility import rolling_realized_volatility
from marketlens.analytics.volume import rolling_volume_zscore, volume_percentile
from marketlens.common.errors import InsufficientDataError
from marketlens.data.models import HistorySeries, OHLCVBar


def bars_to_frame(bars: list[OHLCVBar]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "timestamp": [bar.timestamp for bar in bars],
            "open": [bar.open for bar in bars],
            "high": [bar.high for bar in bars],
            "low": [bar.low for bar in bars],
            "close": [bar.adjusted_close or bar.close for bar in bars],
            "volume": [bar.volume for bar in bars],
        }
    ).sort("timestamp")


def _last_finite(values: np.ndarray[tuple[int], np.dtype[np.float64]]) -> float | None:
    valid = values[np.isfinite(values)]
    return None if valid.size == 0 else float(valid[-1])


def _lagged_finite(
    values: np.ndarray[tuple[int], np.dtype[np.float64]], periods: int
) -> float | None:
    valid = values[np.isfinite(values)]
    return None if valid.size <= periods else float(valid[-periods - 1])


def _points(
    timestamps: list[datetime],
    values: np.ndarray[tuple[int], np.dtype[np.float64]],
    stride: int = 1,
) -> list[TimeSeriesPoint]:
    return [
        TimeSeriesPoint(timestamp=timestamp, value=None if not np.isfinite(value) else float(value))
        for timestamp, value in zip(timestamps[::stride], values[::stride], strict=True)
    ]


class AnalyticsService:
    def calculate(
        self, history: HistorySeries, benchmark: HistorySeries, window: int = 252
    ) -> AnalyticsSnapshot:
        asset_frame = bars_to_frame(history.bars)
        benchmark_frame = bars_to_frame(benchmark.bars).select(
            "timestamp", pl.col("close").alias("benchmark_close")
        )
        aligned = asset_frame.join(benchmark_frame, on="timestamp", how="inner").sort("timestamp")
        if aligned.height < 61:
            raise InsufficientDataError("Analytics require at least 61 aligned daily observations")

        prices = aligned["close"].to_numpy().astype(np.float64)
        benchmark_prices = aligned["benchmark_close"].to_numpy().astype(np.float64)
        volumes = aligned["volume"].to_numpy().astype(np.float64)
        timestamps = aligned["timestamp"].to_list()
        returns = simple_returns(prices)
        benchmark_returns = simple_returns(benchmark_prices)
        volatility = rolling_realized_volatility(returns, window=20)
        drawdowns = drawdown_analysis(prices)
        relative = benchmark_relative_returns(returns, benchmark_returns)
        betas = rolling_beta(returns, benchmark_returns, window=60)
        correlations = rolling_correlation(returns, benchmark_returns, window=60)
        volume_zscores = rolling_volume_zscore(volumes, window=60)
        momentum = momentum_snapshot(prices)
        finite_volatility = volatility[np.isfinite(volatility)]
        latest_return = float(returns[-1]) if np.isfinite(returns[-1]) else None
        lookback_start = max(1, returns.size - window - 1)
        return_history = returns[lookback_start:-1]
        latest_volatility = _last_finite(volatility)
        volatility_history = finite_volatility[:-1]
        high_window = prices[-min(252, prices.size) :]
        stride = max(1, aligned.height // 750)
        return AnalyticsSnapshot(
            symbol=history.symbol,
            benchmark=benchmark.symbol,
            observation_count=aligned.height,
            latest_return=latest_return,
            latest_return_percentile=None
            if latest_return is None
            else historical_percentile(latest_return, return_history),
            comparable_move_frequency=None
            if latest_return is None
            else empirical_exceedance_frequency(latest_return, return_history),
            realized_volatility=latest_volatility,
            volatility_percentile=None
            if latest_volatility is None
            else historical_percentile(latest_volatility, volatility_history),
            current_drawdown=drawdowns.current,
            maximum_drawdown=drawdowns.maximum,
            drawdown_duration=drawdowns.current_duration,
            maximum_drawdown_duration=drawdowns.maximum_duration,
            distance_from_52_week_high=float(prices[-1] / np.max(high_window) - 1),
            momentum_returns=momentum.returns,
            moving_average_distance=momentum.ma_distance,
            volume_zscore=_last_finite(volume_zscores),
            volume_percentile=volume_percentile(volumes),
            rolling_beta=_last_finite(betas),
            previous_beta=_lagged_finite(betas, 20),
            rolling_correlation=_last_finite(correlations),
            previous_correlation=_lagged_finite(correlations, 20),
            benchmark_relative_return=float(relative[-1]) if np.isfinite(relative[-1]) else None,
            drawdown_series=_points(timestamps, drawdowns.series, stride),
            volatility_series=_points(timestamps, volatility, stride),
            relative_performance_series=_points(timestamps, relative, stride),
            status=history.status,
        )
