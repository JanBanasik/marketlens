from pydantic import BaseModel, ConfigDict, Field

from marketlens.insights.models import InsightSeverity


class SeverityThresholds(BaseModel):
    model_config = ConfigDict(frozen=True)

    zscore_notable: float = Field(default=2.0, gt=0)
    zscore_high: float = Field(default=3.0, gt=0)
    zscore_extreme: float = Field(default=4.0, gt=0)
    tail_notable: float = Field(default=5.0, gt=0, le=50)
    tail_high: float = Field(default=2.5, gt=0, le=50)
    tail_extreme: float = Field(default=0.5, gt=0, le=50)


def severity_from_zscore(
    zscore: float, thresholds: SeverityThresholds | None = None
) -> InsightSeverity:
    thresholds = thresholds or SeverityThresholds()
    magnitude = abs(zscore)
    if magnitude >= thresholds.zscore_extreme:
        return InsightSeverity.EXTREME
    if magnitude >= thresholds.zscore_high:
        return InsightSeverity.HIGH
    if magnitude >= thresholds.zscore_notable:
        return InsightSeverity.NOTABLE
    return InsightSeverity.INFO


def severity_from_tail_percentile(
    percentile: float, thresholds: SeverityThresholds | None = None
) -> InsightSeverity:
    thresholds = thresholds or SeverityThresholds()
    tail = min(percentile, 100 - percentile)
    if tail <= thresholds.tail_extreme:
        return InsightSeverity.EXTREME
    if tail <= thresholds.tail_high:
        return InsightSeverity.HIGH
    if tail <= thresholds.tail_notable:
        return InsightSeverity.NOTABLE
    return InsightSeverity.INFO


def severity_from_magnitude(
    magnitude: float, notable: float, high: float, extreme: float
) -> InsightSeverity:
    magnitude = abs(magnitude)
    if magnitude >= extreme:
        return InsightSeverity.EXTREME
    if magnitude >= high:
        return InsightSeverity.HIGH
    if magnitude >= notable:
        return InsightSeverity.NOTABLE
    return InsightSeverity.INFO
