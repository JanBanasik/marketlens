from datetime import datetime

from pydantic import BaseModel, Field

from marketlens.data.models import MarketDataStatus


class TimeSeriesPoint(BaseModel):
    timestamp: datetime
    value: float | None


class AnalyticsSnapshot(BaseModel):
    symbol: str
    benchmark: str
    observation_count: int
    latest_return: float | None
    latest_return_percentile: float | None
    comparable_move_frequency: float | None
    realized_volatility: float | None
    volatility_percentile: float | None
    current_drawdown: float
    maximum_drawdown: float
    drawdown_duration: int
    maximum_drawdown_duration: int
    distance_from_52_week_high: float | None
    momentum_returns: dict[int, float | None]
    moving_average_distance: dict[int, float | None]
    volume_zscore: float | None
    volume_percentile: float | None
    rolling_beta: float | None
    previous_beta: float | None
    rolling_correlation: float | None
    previous_correlation: float | None
    benchmark_relative_return: float | None
    drawdown_series: list[TimeSeriesPoint] = Field(default_factory=list)
    volatility_series: list[TimeSeriesPoint] = Field(default_factory=list)
    relative_performance_series: list[TimeSeriesPoint] = Field(default_factory=list)
    status: MarketDataStatus
