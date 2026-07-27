from __future__ import annotations

from datetime import datetime

from marketlens.data.cache.history import ParquetHistoryCache
from marketlens.data.cache.memory import MemoryTTLCache
from marketlens.data.models import (
    CompanyProfile,
    DataKind,
    HistorySeries,
    Instrument,
    InstrumentSearchResult,
    MarketDataStatus,
    MarketOverview,
    NewsArticle,
    Quote,
)
from marketlens.data.providers.base import MarketDataProvider


class CachedMarketDataProvider:
    """Adds transparent fresh caching while preserving origin timestamps and cache age."""

    def __init__(
        self,
        provider: MarketDataProvider,
        quote_cache: MemoryTTLCache[Quote],
        history_cache: ParquetHistoryCache,
    ) -> None:
        self.provider = provider
        self.name = provider.name
        self.quote_cache = quote_cache
        self.history_cache = history_cache

    async def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        return await self.provider.search_instruments(query)

    async def get_instrument(self, symbol: str) -> Instrument:
        return await self.provider.get_instrument(symbol)

    async def get_quote(self, symbol: str) -> Quote:
        normalized = symbol.upper()
        hit = self.quote_cache.get(normalized)
        if hit is not None:
            source = hit.value
            return source.model_copy(
                update={
                    "status": MarketDataStatus(
                        source_id=source.status.source_id,
                        source_url=source.status.source_url,
                        provider=source.status.provider,
                        latest_observation=source.status.latest_observation,
                        data_kind=DataKind.CACHED,
                        original_data_kind=(
                            source.status.original_data_kind or source.status.data_kind
                        ),
                        availability=source.status.availability,
                        exchange_timezone=source.status.exchange_timezone,
                        cache_created_at=hit.created_at,
                        cache_age_seconds=hit.age_seconds,
                        stale=hit.stale,
                        synthetic=source.status.synthetic,
                    )
                }
            )
        quote = await self.provider.get_quote(normalized)
        self.quote_cache.set(normalized, quote)
        return quote

    async def get_history(
        self,
        symbol: str,
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HistorySeries:
        normalized = symbol.upper()
        # Range requests are sliced after retrieving the complete cached daily series.
        hit = self.history_cache.get(normalized, interval)
        if hit is None:
            series = await self.provider.get_history(normalized, interval)
            self.history_cache.set(series)
        else:
            series = hit.value
        if start is None and end is None:
            return series
        bars = [
            bar
            for bar in series.bars
            if (start is None or bar.timestamp >= start) and (end is None or bar.timestamp <= end)
        ]
        return series.model_copy(update={"bars": bars})

    async def get_company_profile(self, symbol: str) -> CompanyProfile:
        return await self.provider.get_company_profile(symbol)

    async def get_benchmark(self, symbol: str = "SPY") -> HistorySeries:
        return await self.get_history(symbol)

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
        return await self.provider.get_news(symbol, limit)

    async def get_market_overview(self) -> MarketOverview:
        return await self.provider.get_market_overview()

    async def close(self) -> None:
        close = getattr(self.provider, "close", None)
        if close is not None:
            await close()
