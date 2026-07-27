from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Protocol, runtime_checkable

from marketlens.data.models import DataKind, NewsArticle
from marketlens.data.providers.base import MarketDataProvider
from marketlens.events.models import (
    EventDataQuality,
    EventImportance,
    EventProvenance,
    EventRateLimitPolicy,
    MarketEvent,
    MarketEventType,
)
from marketlens.news.sources import NewsSource

_PROVIDER_IDENTITIES: dict[str, tuple[str, str]] = {
    "MarketLens Synthetic": (
        "marketlens_mock",
        "https://github.com/JanBanasik/marketlens",
    ),
    "Tiingo": ("tiingo", "https://www.tiingo.com/"),
    "Alpaca IEX": ("alpaca", "https://alpaca.markets/data"),
    "Tiingo + Alpaca IEX": ("alpaca", "https://alpaca.markets/data"),
    "Alpha Vantage": ("alpha_vantage", "https://www.alphavantage.co/"),
}

_SOURCE_URLS: dict[str, str] = {
    "marketlens_mock": "https://github.com/JanBanasik/marketlens",
    "tiingo": "https://www.tiingo.com/",
    "alpaca": "https://alpaca.markets/data",
    "alpha_vantage": "https://www.alphavantage.co/",
    "federal_reserve": "https://www.federalreserve.gov/feeds/feeds.htm",
    "sec_edgar": "https://data.sec.gov/",
}


@runtime_checkable
class MarketEventSource(Protocol):
    source_id: str
    name: str
    source_url: str
    rate_limit_policy: EventRateLimitPolicy

    async def latest(self, symbol: str | None, limit: int) -> list[MarketEvent]: ...

    async def close(self) -> None: ...


def _stable_event_id(source_id: str, value: str) -> str:
    return f"{source_id}-{sha256(value.encode()).hexdigest()[:24]}"


def _summary(article: NewsArticle) -> str:
    summary = article.summary or article.title
    return summary.strip()[:1200]


def event_from_article(
    article: NewsArticle,
    *,
    event_type: MarketEventType,
    importance: EventImportance,
    quality: EventDataQuality,
    fallback_source_url: str,
) -> MarketEvent:
    source_url = _SOURCE_URLS.get(article.source_id, fallback_source_url)
    return MarketEvent(
        id=_stable_event_id(article.source_id, article.id),
        event_type=event_type,
        title=article.title.strip()[:300],
        summary=_summary(article),
        occurred_at=article.published_at,
        published_at=article.published_at,
        related_symbols=article.related_symbols,
        importance=importance,
        source_name=article.source,
        canonical_url=article.url,
        provenance=EventProvenance(
            source_id=article.source_id,
            source_url=source_url,
            data_kind=DataKind.DELAYED,
            quality=quality,
        ),
    )


class ProviderNewsEventSource:
    rate_limit_policy = EventRateLimitPolicy.PROVIDER_MANAGED

    def __init__(self, provider: MarketDataProvider) -> None:
        self._provider = provider
        self.name = provider.name
        self.source_id, self.source_url = _PROVIDER_IDENTITIES.get(
            provider.name,
            ("provider_news", "https://github.com/JanBanasik/marketlens"),
        )

    async def latest(self, symbol: str | None, limit: int) -> list[MarketEvent]:
        articles = await self._provider.get_news(symbol=symbol, limit=limit)
        return [
            event_from_article(
                article,
                event_type=MarketEventType.NEWS,
                importance=EventImportance.MEDIUM,
                quality=EventDataQuality.PROVIDER_REPORTED,
                fallback_source_url=self.source_url,
            )
            for article in articles
        ]

    async def close(self) -> None:
        return None


class NewsEventSourceAdapter:
    def __init__(
        self,
        source: NewsSource,
        *,
        source_id: str,
        source_url: str,
        event_type: MarketEventType,
        importance: EventImportance,
        rate_limit_policy: EventRateLimitPolicy,
    ) -> None:
        self._source = source
        self.source_id = source_id
        self.name = source.name
        self.source_url = source_url
        self.event_type = event_type
        self.importance = importance
        self.rate_limit_policy = rate_limit_policy

    async def latest(self, symbol: str | None, limit: int) -> list[MarketEvent]:
        articles = await self._source.latest(symbol, limit)
        return [
            event_from_article(
                article,
                event_type=self.event_type,
                importance=self.importance,
                quality=EventDataQuality.PRIMARY_SOURCE,
                fallback_source_url=self.source_url,
            )
            for article in articles
        ]

    async def close(self) -> None:
        await self._source.close()


class MockMarketEventSource:
    source_id = "marketlens_mock"
    name = "MarketLens Synthetic"
    source_url = "https://github.com/JanBanasik/marketlens"
    rate_limit_policy = EventRateLimitPolicy.NONE
    _anchor = datetime(2026, 7, 24, 20, tzinfo=UTC)

    @classmethod
    def _event(
        cls,
        symbol: str,
        *,
        slug: str,
        event_type: MarketEventType,
        title: str,
        summary: str,
        occurred_at: datetime,
        importance: EventImportance,
    ) -> MarketEvent:
        return MarketEvent(
            id=f"marketlens_mock-{symbol.lower()}-{slug}",
            event_type=event_type,
            title=title,
            summary=summary,
            occurred_at=occurred_at,
            published_at=occurred_at,
            related_symbols=[symbol],
            importance=importance,
            source_name=cls.name,
            canonical_url=f"{cls.source_url}#synthetic-{symbol.lower()}-{slug}",
            provenance=EventProvenance(
                source_id=cls.source_id,
                source_url=cls.source_url,
                data_kind=DataKind.SIMULATED,
                quality=EventDataQuality.SIMULATED,
            ),
        )

    async def latest(self, symbol: str | None, limit: int) -> list[MarketEvent]:
        symbols = [symbol.upper()] if symbol else ["AAPL", "SPY"]
        events: list[MarketEvent] = []
        for item in symbols:
            events.extend(
                [
                    self._event(
                        item,
                        slug="price-volume",
                        event_type=MarketEventType.NEWS,
                        title=f"Synthetic price-and-volume scenario for {item}",
                        summary=(
                            "Deterministic demonstration data marks an unusually large daily "
                            "move and elevated volume; this is not an observed market event."
                        ),
                        occurred_at=self._anchor,
                        importance=EventImportance.HIGH,
                    ),
                    self._event(
                        item,
                        slug="opening-gap",
                        event_type=MarketEventType.CORPORATE_ACTION,
                        title=f"Synthetic opening-gap scenario for {item}",
                        summary=(
                            "Deterministic demonstration data includes an opening gap for "
                            "timeline and event-study testing."
                        ),
                        occurred_at=self._anchor - timedelta(days=7),
                        importance=EventImportance.MEDIUM,
                    ),
                ]
            )
        return sorted(events, key=lambda event: (event.occurred_at, event.id), reverse=True)[:limit]

    async def close(self) -> None:
        return None
