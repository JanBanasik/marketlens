from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class InsightSeverity(StrEnum):
    INFO = "info"
    NOTABLE = "notable"
    HIGH = "high"
    EXTREME = "extreme"


class InsightDirection(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class DataQuality(StrEnum):
    SUFFICIENT = "sufficient"
    LIMITED = "limited"
    SYNTHETIC = "synthetic"


EvidenceValue = float | int | str


class QuantitativeInsight(BaseModel):
    insight_type: str
    headline: str
    explanation: str
    evidence: dict[str, EvidenceValue]
    historical_window: str
    severity: InsightSeverity
    direction: InsightDirection
    timestamp: datetime
    strength_score: float = Field(ge=0, le=100)
    data_quality: DataQuality


class InsightResponse(BaseModel):
    symbol: str
    benchmark: str
    generated_at: datetime
    insights: list[QuantitativeInsight]
