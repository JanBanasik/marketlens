from datetime import UTC, datetime, timedelta

import pytest
from marketlens.common.errors import ProviderRateLimitError, ProviderUnavailableError
from marketlens.data.models import DataKind, NewsArticle
from marketlens.data.providers.mock import MockMarketDataProvider
from marketlens.events import (
    EventDataQuality,
    EventImportance,
    EventProvenance,
    EventRateLimitPolicy,
    EventService,
    EventSourceState,
    MarketEvent,
    MarketEventSource,
    MarketEventType,
    MockMarketEventSource,
    ProviderNewsEventSource,
)
from pydantic import ValidationError

NOW = datetime(2026, 7, 27, 18, tzinfo=UTC)


def event(
    source_id: str,
    minute: int,
    *,
    event_type: MarketEventType = MarketEventType.NEWS,
    url: str | None = None,
) -> MarketEvent:
    occurred_at = NOW - timedelta(minutes=minute)
    return MarketEvent(
        id=f"{source_id}-{minute}",
        event_type=event_type,
        title=f"Event {source_id} {minute}",
        summary="A concise factual summary.",
        occurred_at=occurred_at,
        published_at=occurred_at,
        related_symbols=["aapl", "AAPL"],
        importance=EventImportance.MEDIUM,
        source_name=source_id,
        canonical_url=url or f"https://example.com/{source_id}/{minute}",
        provenance=EventProvenance(
            source_id=source_id,
            source_url=f"https://example.com/{source_id}",
            data_kind=DataKind.END_OF_DAY,
            quality=EventDataQuality.PRIMARY_SOURCE,
        ),
    )


class EmptyProvider(MockMarketDataProvider):
    name = "Empty Provider"


class StaticSource:
    source_url = "https://example.com/source"
    rate_limit_policy = EventRateLimitPolicy.NONE

    def __init__(self, source_id: str, events: list[MarketEvent]) -> None:
        self.source_id = source_id
        self.name = source_id
        self.events = events
        self.calls = 0

    async def latest(self, symbol: str | None, limit: int) -> list[MarketEvent]:
        self.calls += 1
        return self.events[:limit]

    async def close(self) -> None:
        return None


class FailingSource(StaticSource):
    def __init__(self, source_id: str, error: Exception) -> None:
        super().__init__(source_id, [])
        self.error = error

    async def latest(self, symbol: str | None, limit: int) -> list[MarketEvent]:
        self.calls += 1
        raise self.error


def test_market_event_is_immutable_and_normalizes_symbols() -> None:
    item = event("primary", 0)

    assert item.related_symbols == ["AAPL"]
    with pytest.raises(ValidationError):
        item.title = "Changed"  # type: ignore[misc]

    with pytest.raises(ValidationError, match="timezone"):
        MarketEvent(
            **item.model_dump(exclude={"occurred_at"}),
            occurred_at=datetime(2026, 7, 27, 18),
        )


@pytest.mark.asyncio
async def test_provider_news_is_normalized_to_the_shared_contract() -> None:
    article = NewsArticle(
        id="wire-1",
        source_id="alpaca",
        title="Issuer publishes an update",
        source="Example Wire",
        published_at=NOW,
        url="https://example.com/story",
        summary="Verified provider summary.",
        related_symbols=["AAPL"],
    )

    class Provider(EmptyProvider):
        name = "Alpaca IEX"

        async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
            return [article]

    source = ProviderNewsEventSource(Provider())
    result = await source.latest("AAPL", 10)

    assert isinstance(source, MarketEventSource)
    assert result[0].event_type is MarketEventType.NEWS
    assert result[0].provenance.source_id == "alpaca"
    assert result[0].provenance.quality is EventDataQuality.PROVIDER_REPORTED
    assert result[0].related_symbols == ["AAPL"]


@pytest.mark.asyncio
async def test_mock_events_are_deterministic_and_explicitly_simulated() -> None:
    source = MockMarketEventSource()

    first = await source.latest("AAPL", 10)
    second = await source.latest("aapl", 10)

    assert first == second
    assert first[0].provenance.data_kind is DataKind.SIMULATED
    assert first[0].provenance.quality is EventDataQuality.SIMULATED
    assert "not an observed market event" in first[0].summary


@pytest.mark.asyncio
async def test_event_service_deduplicates_orders_filters_and_preserves_source_diversity() -> None:
    provider_events = [event("provider_news", index) for index in range(4)]
    primary_event = event("primary", 20, event_type=MarketEventType.FILING)
    duplicate = primary_event.model_copy(
        update={
            "id": "duplicate",
            "canonical_url": provider_events[0].canonical_url,
        }
    )
    provider = EmptyProvider()
    provider_source = StaticSource("provider_news", provider_events)
    primary_source = StaticSource("primary", [duplicate, primary_event])
    service = EventService([provider_source, primary_source])

    result = await service.latest(provider, symbol="AAPL", limit=3)

    assert [item.occurred_at for item in result.events] == sorted(
        [item.occurred_at for item in result.events], reverse=True
    )
    assert len({str(item.canonical_url) for item in result.events}) == len(result.events)
    assert {item.provenance.source_id for item in result.events} == {
        "provider_news",
        "primary",
    }

    filings = await service.latest(
        provider,
        symbol="AAPL",
        start=NOW - timedelta(hours=1),
        event_types=frozenset({MarketEventType.FILING}),
        limit=10,
    )
    assert filings.cache.hit is True
    assert filings.events == [primary_event]
    assert provider_source.calls == primary_source.calls == 1


@pytest.mark.asyncio
async def test_source_failure_and_rate_limit_are_explicit_without_hiding_success() -> None:
    successful = StaticSource("federal_reserve", [event("federal_reserve", 2)])
    unavailable = FailingSource("sec_edgar", ProviderUnavailableError("upstream detail"))
    rate_limited = FailingSource("provider_news", ProviderRateLimitError("quota reached"))
    rate_limited.rate_limit_policy = EventRateLimitPolicy.PROVIDER_MANAGED
    service = EventService([successful, unavailable, rate_limited])

    result = await service.latest(EmptyProvider(), limit=10)

    assert [item.id for item in result.events] == ["federal_reserve-2"]
    assert result.partial is True
    states = {source.source_id: source.state for source in result.sources}
    assert states == {
        "federal_reserve": EventSourceState.AVAILABLE,
        "sec_edgar": EventSourceState.UNAVAILABLE,
        "provider_news": EventSourceState.RATE_LIMITED,
    }
    assert result.sources[-1].rate_limit_policy is EventRateLimitPolicy.PROVIDER_MANAGED


@pytest.mark.asyncio
async def test_successful_empty_results_are_cached_with_explicit_metadata() -> None:
    source = StaticSource("primary", [])
    service = EventService([source], cache_ttl_seconds=60)
    provider = EmptyProvider()

    first = await service.latest(provider, limit=10)
    second = await service.latest(provider, limit=10)

    assert first.events == second.events == []
    assert first.cache.hit is False
    assert first.cache.created_at is not None
    assert second.cache.hit is True
    assert second.cache.ttl_seconds == 60
    assert source.calls == 1


@pytest.mark.asyncio
async def test_event_service_rejects_unbounded_limits() -> None:
    with pytest.raises(ValueError, match="between 1 and 100"):
        await EventService().latest(EmptyProvider(), limit=101)
