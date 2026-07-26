from pydantic import BaseModel, ConfigDict, Field

from marketlens.insights.severity import SeverityThresholds


class InsightRuleConfig(BaseModel):
    """Centralized thresholds; percentages are decimal returns unless named percentile."""

    model_config = ConfigDict(frozen=True)

    return_lookback: int = Field(
        default=504, ge=60, description="Prior sessions used for return context"
    )
    severity: SeverityThresholds = Field(default_factory=SeverityThresholds)
    volume_window: int = Field(default=60, ge=20)
    volatility_window: int = Field(default=20, ge=10)
    volatility_comparison_lag: int = Field(default=10, ge=5)
    volatility_breakout_ratio: float = Field(default=1.35, gt=1)
    high_lookback: int = Field(default=252, ge=60)
    high_distance_notable: float = Field(default=0.10, gt=0)
    high_distance_high: float = Field(default=0.20, gt=0)
    high_distance_extreme: float = Field(default=0.35, gt=0)
    drawdown_notable: float = Field(default=0.10, gt=0)
    drawdown_high: float = Field(default=0.20, gt=0)
    drawdown_extreme: float = Field(default=0.35, gt=0)
    momentum_short_window: int = Field(default=20, ge=5)
    momentum_long_window: int = Field(default=60, ge=20)
    momentum_notable: float = Field(default=0.08, gt=0)
    momentum_high: float = Field(default=0.18, gt=0)
    momentum_extreme: float = Field(default=0.30, gt=0)
    moving_average_fast: int = Field(default=20, ge=5)
    moving_average_slow: int = Field(default=50, ge=20)
    benchmark_window: int = Field(default=60, ge=20)
    benchmark_change_lag: int = Field(default=20, ge=5)
    beta_change_notable: float = Field(default=0.25, gt=0)
    beta_change_high: float = Field(default=0.50, gt=0)
    beta_change_extreme: float = Field(default=0.75, gt=0)
    correlation_change_notable: float = Field(default=0.20, gt=0)
    correlation_change_high: float = Field(default=0.35, gt=0)
    correlation_change_extreme: float = Field(default=0.50, gt=0)
    gap_lookback: int = Field(default=20, ge=1)
    gap_notable: float = Field(default=0.02, gt=0)
    gap_high: float = Field(default=0.04, gt=0)
    gap_extreme: float = Field(default=0.07, gt=0)
