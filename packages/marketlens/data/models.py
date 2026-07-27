from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class AssetType(StrEnum):
    EQUITY = "equity"
    ETF = "etf"
    INDEX = "index"
    FX = "fx"
    COMMODITY = "commodity"
    YIELD = "yield"


class DataKind(StrEnum):
    REAL_TIME = "real_time"
    DELAYED = "delayed"
    END_OF_DAY = "end_of_day"
    CACHED = "cached"
    SIMULATED = "simulated"


class SourceAvailability(StrEnum):
    AVAILABLE = "available"
    UNSUPPORTED = "unsupported"
    DISABLED = "disabled"
    UNCONFIGURED = "unconfigured"
    ENTITLEMENT_UNKNOWN = "entitlement_unknown"
    UNENTITLED = "unentitled"
    UNAVAILABLE = "unavailable"


class MarketDataStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    source_url: HttpUrl
    provider: str
    latest_observation: datetime
    data_kind: DataKind
    original_data_kind: DataKind | None = None
    availability: SourceAvailability = SourceAvailability.AVAILABLE
    exchange_timezone: str
    cache_created_at: datetime | None = None
    cache_age_seconds: float = Field(default=0, ge=0)
    stale: bool = False
    synthetic: bool = False

    @field_validator("source_id")
    @classmethod
    def validate_source_id(cls, value: str) -> str:
        normalized = value.strip().lower()
        if (
            not normalized
            or len(normalized) > 64
            or not all(character.isalnum() or character in "_-" for character in normalized)
        ):
            raise ValueError("Invalid source ID")
        return normalized


class Instrument(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    name: str
    exchange: str
    asset_type: AssetType
    currency: str
    timezone: str = "America/New_York"
    benchmark_symbol: str = "SPY"

    @field_validator("symbol")
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        value = value.strip().upper()
        if not value or len(value) > 15 or not all(c.isalnum() or c in ".-^=" for c in value):
            raise ValueError("Invalid symbol")
        return value


class InstrumentSearchResult(Instrument):
    match_score: float = Field(default=1.0, ge=0, le=1)


class Quote(BaseModel):
    model_config = ConfigDict(frozen=True)

    symbol: str
    current_price: float
    absolute_change: float
    percentage_change: float
    open: float
    high: float
    low: float
    previous_close: float
    volume: int = Field(ge=0)
    timestamp: datetime
    currency: str
    exchange: str
    status: MarketDataStatus


class OHLCVBar(BaseModel):
    model_config = ConfigDict(frozen=True)

    timestamp: datetime
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    adjusted_close: float | None = Field(default=None, gt=0)
    volume: int = Field(ge=0)

    @field_validator("high")
    @classmethod
    def high_is_positive(cls, value: float) -> float:
        return value


class HistorySeries(BaseModel):
    symbol: str
    interval: str
    bars: list[OHLCVBar]
    status: MarketDataStatus


class CompanyProfile(BaseModel):
    symbol: str
    name: str
    description: str | None = None
    sector: str | None = None
    industry: str | None = None
    website: HttpUrl | None = None
    market_cap: float | None = None
    employees: int | None = None
    status: MarketDataStatus


class NewsArticle(BaseModel):
    id: str
    source_id: str
    title: str
    source: str
    published_at: datetime
    url: HttpUrl
    summary: str | None = None
    related_symbols: list[str] = Field(default_factory=list)


class BenchmarkReference(BaseModel):
    symbol: str
    name: str
    reason: str


class MarketMover(BaseModel):
    symbol: str
    name: str
    price: float
    percentage_change: float


class MarketSection(BaseModel):
    name: str
    supported: bool
    reason: str | None = None
    quotes: list[Quote] = Field(default_factory=list)


class MarketOverview(BaseModel):
    indices: MarketSection
    fx: MarketSection
    commodities: MarketSection
    yields: MarketSection
    breadth: MarketSection
    gainers: list[MarketMover]
    losers: list[MarketMover]
    risk_regime: str
    risk_score: float
    news: list[NewsArticle]
    status: MarketDataStatus
