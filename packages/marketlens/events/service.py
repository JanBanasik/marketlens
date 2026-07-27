from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime

import structlog

from marketlens.common.errors import (
    ProviderEntitlementError,
    ProviderRateLimitError,
)
from marketlens.data.cache import MemoryTTLCache
from marketlens.data.providers.base import MarketDataProvider
from marketlens.events.models import (
    EventCacheStatus,
    EventSourceState,
    EventSourceStatus,
    MarketEvent,
    MarketEventResponse,
    MarketEventType,
)
from marketlens.events.sources import MarketEventSource, ProviderNewsEventSource

logger = structlog.get_logger(__name__)


@dataclass(frozen=True)
class _CachedEvents:
    events: tuple[MarketEvent, ...]
    sources: tuple[EventSourceStatus, ...]


class EventService:
    """Aggregates provider-neutral events while isolating each upstream source."""

    def __init__(
        self,
        sources: list[MarketEventSource] | None = None,
        *,
        cache_ttl_seconds: float = 300,
    ) -> None:
        self._sources = sources or []
        self._cache = MemoryTTLCache[_CachedEvents](cache_ttl_seconds)
        self._fetch_lock = asyncio.Lock()

    @staticmethod
    def _ordered(events: list[MarketEvent]) -> list[MarketEvent]:
        return sorted(
            events,
            key=lambda event: (event.occurred_at, event.published_at, event.id),
            reverse=True,
        )

    @classmethod
    def _deduplicated(cls, events: list[MarketEvent]) -> list[MarketEvent]:
        unique: list[MarketEvent] = []
        urls: set[str] = set()
        event_keys: set[tuple[MarketEventType, str, datetime]] = set()
        for event in cls._ordered(events):
            url_key = str(event.canonical_url).rstrip("/").casefold()
            event_key = (
                event.event_type,
                " ".join(event.title.casefold().split()),
                event.occurred_at.replace(second=0, microsecond=0),
            )
            if url_key in urls or event_key in event_keys:
                continue
            urls.add(url_key)
            event_keys.add(event_key)
            unique.append(event)
        return unique

    @classmethod
    def _select(cls, events: list[MarketEvent], limit: int) -> list[MarketEvent]:
        ordered = cls._ordered(events)
        selected = list(ordered[:limit])
        source_counts: dict[str, int] = {}
        for event in selected:
            source_id = event.provenance.source_id
            source_counts[source_id] = source_counts.get(source_id, 0) + 1

        for candidate in ordered[limit:]:
            candidate_source = candidate.provenance.source_id
            if source_counts.get(candidate_source, 0):
                continue
            replace_index = next(
                (
                    index
                    for index in range(len(selected) - 1, -1, -1)
                    if source_counts[selected[index].provenance.source_id] > 1
                ),
                None,
            )
            if replace_index is None:
                break
            removed_source = selected[replace_index].provenance.source_id
            source_counts[removed_source] -= 1
            selected[replace_index] = candidate
            source_counts[candidate_source] = 1
        return cls._ordered(selected)

    @staticmethod
    def _filtered(
        events: tuple[MarketEvent, ...] | list[MarketEvent],
        *,
        start: datetime | None,
        end: datetime | None,
        event_types: frozenset[MarketEventType] | None,
    ) -> list[MarketEvent]:
        return [
            event
            for event in events
            if (start is None or event.occurred_at >= start)
            and (end is None or event.occurred_at <= end)
            and (event_types is None or event.event_type in event_types)
        ]

    @staticmethod
    def _partial(statuses: tuple[EventSourceStatus, ...] | list[EventSourceStatus]) -> bool:
        return any(
            status.state
            in {
                EventSourceState.RATE_LIMITED,
                EventSourceState.UNENTITLED,
                EventSourceState.UNAVAILABLE,
            }
            for status in statuses
        )

    def _response(
        self,
        batch: _CachedEvents,
        *,
        start: datetime | None,
        end: datetime | None,
        event_types: frozenset[MarketEventType] | None,
        limit: int,
        cache_hit: bool,
        cache_created_at: datetime | None,
        cache_age_seconds: float,
    ) -> MarketEventResponse:
        filtered = self._filtered(batch.events, start=start, end=end, event_types=event_types)
        return MarketEventResponse(
            events=self._select(filtered, limit),
            sources=list(batch.sources),
            partial=self._partial(batch.sources),
            cache=EventCacheStatus(
                hit=cache_hit,
                ttl_seconds=self._cache.ttl_seconds,
                created_at=cache_created_at,
                age_seconds=cache_age_seconds,
            ),
        )

    async def latest(
        self,
        provider: MarketDataProvider,
        *,
        symbol: str | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
        event_types: frozenset[MarketEventType] | None = None,
        limit: int = 100,
    ) -> MarketEventResponse:
        if not 1 <= limit <= 100:
            raise ValueError("Event limit must be between 1 and 100")
        provider_source = ProviderNewsEventSource(provider)
        sources = list(self._sources)
        if not any(source.source_id == provider_source.source_id for source in sources):
            sources.insert(0, provider_source)
        source_signature = ",".join(source.source_id for source in sources)
        cache_key = f"{provider.name}:{source_signature}:{symbol or '__market__'}"

        cached = self._cache.get(cache_key)
        if cached is not None:
            return self._response(
                cached.value,
                start=start,
                end=end,
                event_types=event_types,
                limit=limit,
                cache_hit=True,
                cache_created_at=cached.created_at,
                cache_age_seconds=cached.age_seconds,
            )

        async with self._fetch_lock:
            cached = self._cache.get(cache_key)
            if cached is not None:
                return self._response(
                    cached.value,
                    start=start,
                    end=end,
                    event_types=event_types,
                    limit=limit,
                    cache_hit=True,
                    cache_created_at=cached.created_at,
                    cache_age_seconds=cached.age_seconds,
                )

            results = await asyncio.gather(
                *(source.latest(symbol, 100) for source in sources), return_exceptions=True
            )
            events: list[MarketEvent] = []
            statuses: list[EventSourceStatus] = []
            had_success = False
            for source, result in zip(sources, results, strict=True):
                if isinstance(result, BaseException):
                    if isinstance(result, asyncio.CancelledError):
                        raise result
                    if isinstance(result, ProviderRateLimitError):
                        state = EventSourceState.RATE_LIMITED
                    elif isinstance(result, ProviderEntitlementError):
                        state = EventSourceState.UNENTITLED
                    else:
                        state = EventSourceState.UNAVAILABLE
                    logger.warning(
                        "event_source_unavailable", source_id=source.source_id, state=state
                    )
                    event_count = 0
                else:
                    had_success = True
                    events.extend(result)
                    event_count = len(result)
                    state = EventSourceState.AVAILABLE if result else EventSourceState.EMPTY
                statuses.append(
                    EventSourceStatus(
                        source_id=source.source_id,
                        source_name=source.name,
                        state=state,
                        event_count=event_count,
                        rate_limit_policy=source.rate_limit_policy,
                    )
                )

            batch = _CachedEvents(events=tuple(self._deduplicated(events)), sources=tuple(statuses))
            created_at = None
            if had_success:
                created_at = self._cache.set(cache_key, batch).created_at
            return self._response(
                batch,
                start=start,
                end=end,
                event_types=event_types,
                limit=limit,
                cache_hit=False,
                cache_created_at=created_at,
                cache_age_seconds=0,
            )

    async def close(self) -> None:
        await asyncio.gather(*(source.close() for source in self._sources), return_exceptions=True)
