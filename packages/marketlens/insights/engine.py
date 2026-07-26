from __future__ import annotations

from datetime import UTC, datetime

import numpy as np

from marketlens.analytics.beta import rolling_beta
from marketlens.analytics.correlation import rolling_correlation
from marketlens.analytics.drawdowns import drawdown_analysis, rolling_max_drawdown
from marketlens.analytics.momentum import moving_average, period_return
from marketlens.analytics.percentiles import empirical_exceedance_frequency, historical_percentile
from marketlens.analytics.returns import simple_returns
from marketlens.analytics.service import bars_to_frame
from marketlens.analytics.volatility import rolling_realized_volatility
from marketlens.analytics.volume import rolling_volume_zscore, volume_percentile
from marketlens.common.errors import InsufficientDataError
from marketlens.data.models import HistorySeries
from marketlens.insights.models import (
    DataQuality,
    InsightDirection,
    InsightResponse,
    InsightSeverity,
    QuantitativeInsight,
)
from marketlens.insights.rules import InsightRuleConfig
from marketlens.insights.severity import (
    severity_from_magnitude,
    severity_from_tail_percentile,
    severity_from_zscore,
)


def _finite_at(values: np.ndarray[tuple[int], np.dtype[np.float64]], lag: int = 0) -> float | None:
    finite = values[np.isfinite(values)]
    return None if finite.size <= lag else float(finite[-lag - 1])


def _direction(value: float, neutral_tolerance: float = 0) -> InsightDirection:
    if value > neutral_tolerance:
        return InsightDirection.POSITIVE
    if value < -neutral_tolerance:
        return InsightDirection.NEGATIVE
    return InsightDirection.NEUTRAL


class InsightEngine:
    def __init__(self, config: InsightRuleConfig | None = None) -> None:
        self.config = config or InsightRuleConfig()

    def _insight(
        self,
        *,
        insight_type: str,
        headline: str,
        explanation: str,
        evidence: dict[str, float | int | str],
        historical_window: str,
        severity: InsightSeverity,
        direction: InsightDirection,
        timestamp: datetime,
        strength: float,
        synthetic: bool,
    ) -> QuantitativeInsight:
        return QuantitativeInsight(
            insight_type=insight_type,
            headline=headline,
            explanation=explanation,
            evidence=evidence,
            historical_window=historical_window,
            severity=severity,
            direction=direction,
            timestamp=timestamp,
            strength_score=min(100, max(0, strength)),
            data_quality=DataQuality.SYNTHETIC if synthetic else DataQuality.SUFFICIENT,
        )

    def generate(self, history: HistorySeries, benchmark: HistorySeries) -> InsightResponse:
        config = self.config
        asset = bars_to_frame(history.bars)
        benchmark_frame = bars_to_frame(benchmark.bars).select("timestamp", "close")
        aligned = asset.join(
            benchmark_frame, on="timestamp", how="inner", suffix="_benchmark"
        ).sort("timestamp")
        minimum = max(config.high_lookback, config.return_lookback) + 1
        if aligned.height < minimum:
            raise InsufficientDataError(
                f"Insight engine requires at least {minimum} aligned observations"
            )

        timestamps: list[datetime] = aligned["timestamp"].to_list()
        latest_timestamp = timestamps[-1]
        prices = aligned["close"].to_numpy().astype(np.float64)
        benchmark_prices = aligned["close_benchmark"].to_numpy().astype(np.float64)
        opens = aligned["open"].to_numpy().astype(np.float64)
        volumes = aligned["volume"].to_numpy().astype(np.float64)
        returns = simple_returns(prices)
        benchmark_returns = simple_returns(benchmark_prices)
        insights: list[QuantitativeInsight] = []
        synthetic = history.status.synthetic

        # 1. Abnormal return: latest observation against the previous two years only.
        return_history = returns[-config.return_lookback - 1 : -1]
        latest_return = float(returns[-1])
        return_percentile = historical_percentile(latest_return, return_history)
        frequency = empirical_exceedance_frequency(latest_return, return_history)
        assert return_percentile is not None and frequency is not None
        return_severity = severity_from_tail_percentile(return_percentile, config.severity)
        insights.append(
            self._insight(
                insight_type="abnormal_return",
                headline=(
                    f"Latest return sits in the {return_percentile:.1f}th historical percentile"
                ),
                explanation=(
                    f"The latest daily return was {latest_return:.2%}. In the preceding "
                    f"{return_history.size} sessions, {frequency:.1%} of absolute moves "
                    "were at least this large."
                ),
                evidence={
                    "daily_return_pct": latest_return * 100,
                    "historical_percentile": return_percentile,
                    "comparable_frequency_pct": frequency * 100,
                    "sample_size": int(return_history.size),
                },
                historical_window=f"{config.return_lookback} prior sessions",
                severity=return_severity,
                direction=_direction(latest_return),
                timestamp=latest_timestamp,
                strength=100 - 2 * min(return_percentile, 100 - return_percentile),
                synthetic=synthetic,
            )
        )

        # 2. Volume spike: current volume against a trailing window that excludes current volume.
        volume_z = rolling_volume_zscore(volumes, config.volume_window)
        latest_volume_z = float(volume_z[-1])
        volume_pct = volume_percentile(volumes, config.high_lookback) or 0.0
        insights.append(
            self._insight(
                insight_type="volume_spike",
                headline=(
                    f"Volume is {latest_volume_z:.1f} standard deviations from its "
                    f"{config.volume_window}-day norm"
                ),
                explanation=(
                    "The z-score compares the latest volume with the mean and sample standard "
                    "deviation of preceding sessions; the current observation is excluded "
                    "from its own baseline."
                ),
                evidence={
                    "volume": int(volumes[-1]),
                    "z_score": latest_volume_z,
                    "historical_percentile": volume_pct,
                },
                historical_window=f"{config.volume_window} preceding sessions",
                severity=severity_from_zscore(latest_volume_z, config.severity),
                direction=InsightDirection.NEUTRAL,
                timestamp=latest_timestamp,
                strength=min(100, abs(latest_volume_z) * 22),
                synthetic=synthetic,
            )
        )

        # 3. Volatility breakout.
        volatility = rolling_realized_volatility(returns, config.volatility_window)
        latest_volatility = _finite_at(volatility)
        prior_volatility = _finite_at(volatility, config.volatility_comparison_lag)
        assert latest_volatility is not None and prior_volatility is not None
        volatility_ratio = latest_volatility / prior_volatility if prior_volatility > 0 else 1.0
        volatility_percentile = historical_percentile(latest_volatility, volatility[:-1]) or 50.0
        vol_severity = severity_from_tail_percentile(volatility_percentile, config.severity)
        if (
            volatility_ratio < config.volatility_breakout_ratio
            and vol_severity != InsightSeverity.INFO
        ):
            vol_severity = InsightSeverity.NOTABLE
        insights.append(
            self._insight(
                insight_type="volatility_breakout",
                headline=(
                    f"{config.volatility_window}-day volatility changed from "
                    f"{prior_volatility:.1%} to {latest_volatility:.1%}"
                ),
                explanation=(
                    f"Annualized realized volatility is {volatility_ratio:.2f}x its level "
                    f"{config.volatility_comparison_lag} sessions ago and is in the "
                    f"{volatility_percentile:.1f}th historical percentile."
                ),
                evidence={
                    "current_annualized_pct": latest_volatility * 100,
                    "prior_annualized_pct": prior_volatility * 100,
                    "ratio": volatility_ratio,
                    "historical_percentile": volatility_percentile,
                },
                historical_window=(
                    f"{config.volatility_window}-day window; "
                    f"{config.volatility_comparison_lag}-session comparison"
                ),
                severity=vol_severity,
                direction=InsightDirection.NEGATIVE
                if volatility_ratio > 1
                else InsightDirection.POSITIVE,
                timestamp=latest_timestamp,
                strength=min(100, max(abs(volatility_ratio - 1) * 100, volatility_percentile)),
                synthetic=synthetic,
            )
        )

        # 4. Distance from rolling high.
        rolling_high = float(np.max(prices[-config.high_lookback :]))
        high_distance = float(prices[-1] / rolling_high - 1)
        insights.append(
            self._insight(
                insight_type="distance_from_52_week_high",
                headline=f"Price is {abs(high_distance):.1%} below its 52-week high",
                explanation=(
                    "The latest adjusted close is compared with the maximum adjusted close "
                    f"over the preceding {config.high_lookback} sessions, including today."
                ),
                evidence={
                    "latest_close": float(prices[-1]),
                    "rolling_high": rolling_high,
                    "distance_pct": high_distance * 100,
                },
                historical_window=f"{config.high_lookback} sessions",
                severity=severity_from_magnitude(
                    high_distance,
                    config.high_distance_notable,
                    config.high_distance_high,
                    config.high_distance_extreme,
                ),
                direction=InsightDirection.NEGATIVE
                if high_distance <= -config.high_distance_notable
                else InsightDirection.NEUTRAL,
                timestamp=latest_timestamp,
                strength=min(100, abs(high_distance) * 250),
                synthetic=synthetic,
            )
        )

        # 5. Current and maximum rolling drawdown.
        drawdowns = drawdown_analysis(prices)
        rolling_drawdowns = rolling_max_drawdown(prices, config.high_lookback)
        max_rolling = _finite_at(rolling_drawdowns) or drawdowns.maximum
        insights.append(
            self._insight(
                insight_type="drawdown",
                headline=f"Current drawdown is {drawdowns.current:.1%}",
                explanation=(
                    "Price has remained below its running peak for "
                    f"{drawdowns.current_duration} sessions. The worst peak-to-trough loss "
                    f"inside the latest {config.high_lookback}-session window is "
                    f"{max_rolling:.1%}."
                ),
                evidence={
                    "current_drawdown_pct": drawdowns.current * 100,
                    "rolling_max_drawdown_pct": max_rolling * 100,
                    "duration_sessions": drawdowns.current_duration,
                },
                historical_window=f"latest {config.high_lookback} sessions",
                severity=severity_from_magnitude(
                    drawdowns.current,
                    config.drawdown_notable,
                    config.drawdown_high,
                    config.drawdown_extreme,
                ),
                direction=InsightDirection.NEGATIVE
                if drawdowns.current < 0
                else InsightDirection.NEUTRAL,
                timestamp=latest_timestamp,
                strength=min(100, abs(drawdowns.current) * 250),
                synthetic=synthetic,
            )
        )

        # 6. Momentum regime.
        short_momentum = period_return(prices, config.momentum_short_window)
        long_momentum = period_return(prices, config.momentum_long_window)
        assert short_momentum is not None and long_momentum is not None
        regime_score = short_momentum + long_momentum
        if short_momentum > 0 and long_momentum > 0:
            regime = "positive across short and medium horizons"
        elif short_momentum < 0 and long_momentum < 0:
            regime = "negative across short and medium horizons"
        else:
            regime = "mixed, indicating possible acceleration or reversal"
        insights.append(
            self._insight(
                insight_type="momentum_regime",
                headline=f"Momentum is {regime}",
                explanation=(
                    f"The {config.momentum_short_window}-session return is "
                    f"{short_momentum:.1%}; the {config.momentum_long_window}-session return "
                    f"is {long_momentum:.1%}. This describes observed path behavior, "
                    "not a forecast."
                ),
                evidence={
                    "short_return_pct": short_momentum * 100,
                    "long_return_pct": long_momentum * 100,
                },
                historical_window=(
                    f"{config.momentum_short_window} and {config.momentum_long_window} sessions"
                ),
                severity=severity_from_magnitude(
                    regime_score,
                    config.momentum_notable,
                    config.momentum_high,
                    config.momentum_extreme,
                ),
                direction=_direction(regime_score),
                timestamp=latest_timestamp,
                strength=min(100, abs(regime_score) * 250),
                synthetic=synthetic,
            )
        )

        # 7. Moving-average crossover state and recent crossing.
        fast = moving_average(prices, config.moving_average_fast)
        slow = moving_average(prices, config.moving_average_slow)
        spread = fast / slow - 1
        current_spread = float(spread[-1])
        recent = spread[-config.gap_lookback :]
        crossed_up = bool(np.any((recent[1:] >= 0) & (recent[:-1] < 0)))
        crossed_down = bool(np.any((recent[1:] <= 0) & (recent[:-1] > 0)))
        crossing = (
            "bullish cross"
            if crossed_up
            else ("bearish cross" if crossed_down else "no recent cross")
        )
        insights.append(
            self._insight(
                insight_type="moving_average_crossover",
                headline=f"Fast/slow average state: {crossing}",
                explanation=(
                    f"The {config.moving_average_fast}-day average is "
                    f"{current_spread:.2%} relative to the "
                    f"{config.moving_average_slow}-day average; crossings are checked over "
                    f"the latest {config.gap_lookback} sessions."
                ),
                evidence={"ma_spread_pct": current_spread * 100, "recent_cross": crossing},
                historical_window=(
                    f"{config.moving_average_fast}/{config.moving_average_slow}-session averages"
                ),
                severity=InsightSeverity.NOTABLE
                if crossed_up or crossed_down
                else InsightSeverity.INFO,
                direction=_direction(current_spread),
                timestamp=latest_timestamp,
                strength=min(100, 40 + abs(current_spread) * 500)
                if crossed_up or crossed_down
                else min(55, abs(current_spread) * 500),
                synthetic=synthetic,
            )
        )

        # 8. Rolling beta change, based on aligned return observations rather than price levels.
        betas = rolling_beta(returns, benchmark_returns, config.benchmark_window)
        current_beta = _finite_at(betas)
        prior_beta = _finite_at(betas, config.benchmark_change_lag)
        assert current_beta is not None and prior_beta is not None
        beta_change = current_beta - prior_beta
        insights.append(
            self._insight(
                insight_type="rolling_beta_change",
                headline=f"Rolling beta changed from {prior_beta:.2f} to {current_beta:.2f}",
                explanation=(
                    "Beta uses covariance of aligned daily returns divided by benchmark "
                    f"return variance over {config.benchmark_window} sessions."
                ),
                evidence={
                    "current_beta": current_beta,
                    "prior_beta": prior_beta,
                    "change": beta_change,
                },
                historical_window=(
                    f"{config.benchmark_window}-session beta; "
                    f"{config.benchmark_change_lag}-session comparison"
                ),
                severity=severity_from_magnitude(
                    beta_change,
                    config.beta_change_notable,
                    config.beta_change_high,
                    config.beta_change_extreme,
                ),
                direction=InsightDirection.NEGATIVE
                if beta_change > config.beta_change_notable
                else InsightDirection.NEUTRAL,
                timestamp=latest_timestamp,
                strength=min(100, abs(beta_change) * 120),
                synthetic=synthetic,
            )
        )

        # 9. Rolling correlation change.
        correlations = rolling_correlation(returns, benchmark_returns, config.benchmark_window)
        current_correlation = _finite_at(correlations)
        prior_correlation = _finite_at(correlations, config.benchmark_change_lag)
        assert current_correlation is not None and prior_correlation is not None
        correlation_change = current_correlation - prior_correlation
        insights.append(
            self._insight(
                insight_type="rolling_correlation_change",
                headline=(
                    f"Benchmark correlation changed from {prior_correlation:.2f} "
                    f"to {current_correlation:.2f}"
                ),
                explanation=(
                    "Correlation is calculated from aligned daily return observations. "
                    "A decline indicates that recent co-movement weakened; it does not "
                    "establish causality."
                ),
                evidence={
                    "current_correlation": current_correlation,
                    "prior_correlation": prior_correlation,
                    "change": correlation_change,
                },
                historical_window=(
                    f"{config.benchmark_window}-session correlation; "
                    f"{config.benchmark_change_lag}-session comparison"
                ),
                severity=severity_from_magnitude(
                    correlation_change,
                    config.correlation_change_notable,
                    config.correlation_change_high,
                    config.correlation_change_extreme,
                ),
                direction=InsightDirection.NEGATIVE
                if correlation_change < -config.correlation_change_notable
                else InsightDirection.NEUTRAL,
                timestamp=latest_timestamp,
                strength=min(100, abs(correlation_change) * 160),
                synthetic=synthetic,
            )
        )

        # 10. Most recent material opening gap in a bounded lookback.
        gaps = opens[1:] / prices[:-1] - 1
        recent_gaps = gaps[-config.gap_lookback :]
        candidates = np.flatnonzero(np.abs(recent_gaps) >= config.gap_notable)
        if candidates.size:
            recent_index = int(candidates[-1])
            gap = float(recent_gaps[recent_index])
            absolute_index = len(gaps) - config.gap_lookback + recent_index + 1
            gap_timestamp = timestamps[absolute_index]
            recency = len(recent_gaps) - recent_index - 1
        else:
            recent_index = int(np.argmax(np.abs(recent_gaps)))
            gap = float(recent_gaps[recent_index])
            gap_timestamp = timestamps[len(gaps) - config.gap_lookback + recent_index + 1]
            recency = len(recent_gaps) - recent_index - 1
        gap_name = "gap up" if gap > 0 else "gap down"
        insights.append(
            self._insight(
                insight_type="opening_gap",
                headline=f"Most recent material opening gap: {gap_name} of {abs(gap):.1%}",
                explanation=(
                    "The open differed from the previous adjusted close by "
                    f"{gap:.1%}; this occurred {recency} sessions before the latest "
                    "observation."
                ),
                evidence={
                    "gap_pct": gap * 100,
                    "sessions_ago": recency,
                    "threshold_pct": config.gap_notable * 100,
                },
                historical_window=f"latest {config.gap_lookback} sessions",
                severity=severity_from_magnitude(
                    gap, config.gap_notable, config.gap_high, config.gap_extreme
                ),
                direction=_direction(gap),
                timestamp=gap_timestamp,
                strength=min(100, abs(gap) * 1200),
                synthetic=synthetic,
            )
        )

        severity_order = {
            InsightSeverity.EXTREME: 3,
            InsightSeverity.HIGH: 2,
            InsightSeverity.NOTABLE: 1,
            InsightSeverity.INFO: 0,
        }
        insights.sort(
            key=lambda item: (severity_order[item.severity], item.strength_score), reverse=True
        )
        return InsightResponse(
            symbol=history.symbol,
            benchmark=benchmark.symbol,
            generated_at=datetime.now(UTC),
            insights=insights,
        )
