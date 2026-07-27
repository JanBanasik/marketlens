from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from marketlens.data.models import DataKind


class MarketEventType(StrEnum):
    NEWS = "news"
    FILING = "filing"
    CENTRAL_BANK = "central_bank"
    EARNINGS = "earnings"
    DIVIDEND = "dividend"
    SPLIT = "split"
    ECONOMIC_RELEASE = "economic_release"
    ANALYST_ACTION = "analyst_action"
    CORPORATE_ACTION = "corporate_action"


class EventImportance(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventDataQuality(StrEnum):
    PRIMARY_SOURCE = "primary_source"
    PROVIDER_REPORTED = "provider_reported"
    SIMULATED = "simulated"


class EventSourceState(StrEnum):
    AVAILABLE = "available"
    EMPTY = "empty"
    RATE_LIMITED = "rate_limited"
    UNENTITLED = "unentitled"
    UNAVAILABLE = "unavailable"


class EventRateLimitPolicy(StrEnum):
    NONE = "none"
    PROVIDER_MANAGED = "provider_managed"
    FIVE_MINUTE_CACHE = "five_minute_cache"
    SEC_FAIR_ACCESS = "sec_fair_access"


class EventProvenance(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    source_url: HttpUrl
    data_kind: DataKind
    quality: EventDataQuality


class MarketEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str = Field(min_length=1, max_length=128)
    event_type: MarketEventType
    title: str = Field(min_length=1, max_length=300)
    summary: str = Field(min_length=1, max_length=1200)
    occurred_at: datetime
    published_at: datetime
    related_symbols: list[str] = Field(default_factory=list)
    importance: EventImportance
    source_name: str = Field(min_length=1, max_length=160)
    canonical_url: HttpUrl
    provenance: EventProvenance

    @field_validator("occurred_at", "published_at")
    @classmethod
    def timestamps_are_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Event timestamps must include a timezone")
        return value.astimezone(UTC)

    @field_validator("related_symbols")
    @classmethod
    def normalize_symbols(cls, values: list[str]) -> list[str]:
        normalized: list[str] = []
        for value in values:
            symbol = value.strip().upper()
            if (
                not symbol
                or len(symbol) > 15
                or not all(character.isalnum() or character in ".-^=" for character in symbol)
            ):
                raise ValueError("Invalid related symbol")
            if symbol not in normalized:
                normalized.append(symbol)
        return normalized


class EventSourceStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")
    source_name: str
    state: EventSourceState
    event_count: int = Field(ge=0)
    rate_limit_policy: EventRateLimitPolicy


class EventCacheStatus(BaseModel):
    model_config = ConfigDict(frozen=True)

    hit: bool
    ttl_seconds: float = Field(ge=0)
    created_at: datetime | None = None
    age_seconds: float = Field(default=0, ge=0)


class MarketEventResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    events: list[MarketEvent]
    sources: list[EventSourceStatus]
    partial: bool
    cache: EventCacheStatus
