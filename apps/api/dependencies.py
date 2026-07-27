from functools import lru_cache

from marketlens.analytics.models import AnalyticsSnapshot
from marketlens.analytics.service import AnalyticsService
from marketlens.common.computation_cache import ComputationCache
from marketlens.data.cache import CachedMarketDataProvider, MemoryTTLCache, ParquetHistoryCache
from marketlens.data.models import Quote
from marketlens.data.providers.alpaca import AlpacaMarketDataClient
from marketlens.data.providers.alpha_vantage import AlphaVantageProvider
from marketlens.data.providers.base import MarketDataProvider
from marketlens.data.providers.composite import CompositeMarketDataProvider
from marketlens.data.providers.mock import MockMarketDataProvider
from marketlens.data.providers.tiingo import TiingoProvider
from marketlens.events import (
    EventImportance,
    EventRateLimitPolicy,
    EventService,
    MarketEventSource,
    MarketEventType,
    MockMarketEventSource,
    NewsEventSourceAdapter,
)
from marketlens.insights.engine import InsightEngine
from marketlens.insights.models import InsightResponse
from marketlens.news.service import NewsService
from marketlens.news.sources import FederalReserveNewsSource, NewsSource, SecEdgarNewsSource
from marketlens.streaming import AlpacaQuoteStreamHub

from apps.api.settings import get_settings


@lru_cache
def _get_provider_cached() -> CachedMarketDataProvider:
    settings = get_settings()
    if settings.provider == "alpha_vantage":
        if not settings.alpha_vantage_api_key:
            raise RuntimeError(
                "MARKETLENS_ALPHA_VANTAGE_API_KEY is required when provider=alpha_vantage"
            )
        raw_provider: MarketDataProvider = AlphaVantageProvider(settings.alpha_vantage_api_key)
    elif settings.provider == "tiingo":
        if not settings.tiingo_api_key:
            raise RuntimeError("MARKETLENS_TIINGO_API_KEY is required when provider=tiingo")
        raw_provider = TiingoProvider(
            settings.tiingo_api_key, history_years=settings.tiingo_history_years
        )
    elif settings.provider == "composite":
        if not settings.tiingo_api_key:
            raise RuntimeError("MARKETLENS_TIINGO_API_KEY is required when provider=composite")
        if not settings.alpaca_api_key or not settings.alpaca_api_secret:
            raise RuntimeError(
                "MARKETLENS_ALPACA_API_KEY and MARKETLENS_ALPACA_API_SECRET are required "
                "when provider=composite"
            )
        raw_provider = CompositeMarketDataProvider(
            TiingoProvider(settings.tiingo_api_key, history_years=settings.tiingo_history_years),
            AlpacaMarketDataClient(settings.alpaca_api_key, settings.alpaca_api_secret),
        )
    else:
        raw_provider = MockMarketDataProvider()
    quote_cache_ttl = settings.quote_cache_ttl_seconds
    if settings.provider == "tiingo":
        quote_cache_ttl = max(quote_cache_ttl, settings.tiingo_min_quote_cache_ttl_seconds)
    return CachedMarketDataProvider(
        raw_provider,
        quote_cache=MemoryTTLCache[Quote](quote_cache_ttl),
        history_cache=ParquetHistoryCache(
            settings.cache_directory / settings.provider,
            settings.history_cache_ttl_seconds,
        ),
    )


async def get_provider() -> MarketDataProvider:
    return _get_provider_cached()


@lru_cache
def _get_analytics_service_cached() -> AnalyticsService:
    return AnalyticsService()


async def get_analytics_service() -> AnalyticsService:
    return _get_analytics_service_cached()


@lru_cache
def _get_insight_engine_cached() -> InsightEngine:
    return InsightEngine()


async def get_insight_engine() -> InsightEngine:
    return _get_insight_engine_cached()


@lru_cache
def _get_analytics_cache_cached() -> ComputationCache[AnalyticsSnapshot]:
    return ComputationCache(get_settings().analytics_cache_ttl_seconds)


async def get_analytics_cache() -> ComputationCache[AnalyticsSnapshot]:
    return _get_analytics_cache_cached()


@lru_cache
def _get_insights_cache_cached() -> ComputationCache[InsightResponse]:
    return ComputationCache(get_settings().analytics_cache_ttl_seconds)


async def get_insights_cache() -> ComputationCache[InsightResponse]:
    return _get_insights_cache_cached()


@lru_cache
def _get_news_service_cached() -> NewsService:
    settings = get_settings()
    sources: list[NewsSource] = []
    if settings.primary_news_enabled:
        sources.append(
            FederalReserveNewsSource(cache_ttl_seconds=settings.primary_news_cache_ttl_seconds)
        )
        if settings.sec_user_agent:
            sources.append(
                SecEdgarNewsSource(
                    settings.sec_user_agent,
                    cache_ttl_seconds=settings.primary_news_cache_ttl_seconds,
                )
            )
    return NewsService(sources, cache_ttl_seconds=settings.primary_news_cache_ttl_seconds)


async def get_news_service() -> NewsService:
    return _get_news_service_cached()


@lru_cache
def _get_event_service_cached() -> EventService:
    settings = get_settings()
    sources: list[MarketEventSource] = []
    if settings.provider == "mock":
        sources.append(MockMarketEventSource())
    if settings.primary_news_enabled:
        sources.append(
            NewsEventSourceAdapter(
                FederalReserveNewsSource(cache_ttl_seconds=settings.primary_news_cache_ttl_seconds),
                source_id="federal_reserve",
                source_url="https://www.federalreserve.gov/feeds/feeds.htm",
                event_type=MarketEventType.CENTRAL_BANK,
                importance=EventImportance.HIGH,
                rate_limit_policy=EventRateLimitPolicy.FIVE_MINUTE_CACHE,
            )
        )
        if settings.sec_user_agent:
            sources.append(
                NewsEventSourceAdapter(
                    SecEdgarNewsSource(
                        settings.sec_user_agent,
                        cache_ttl_seconds=settings.primary_news_cache_ttl_seconds,
                    ),
                    source_id="sec_edgar",
                    source_url="https://data.sec.gov/",
                    event_type=MarketEventType.FILING,
                    importance=EventImportance.HIGH,
                    rate_limit_policy=EventRateLimitPolicy.SEC_FAIR_ACCESS,
                )
            )
    return EventService(sources, cache_ttl_seconds=settings.event_cache_ttl_seconds)


async def get_event_service() -> EventService:
    return _get_event_service_cached()


@lru_cache
def _get_quote_stream_hub_cached() -> AlpacaQuoteStreamHub | None:
    settings = get_settings()
    if not settings.alpaca_api_key or not settings.alpaca_api_secret:
        return None
    return AlpacaQuoteStreamHub(
        settings.alpaca_api_key,
        settings.alpaca_api_secret,
        max_symbols=settings.alpaca_stream_max_symbols,
        max_subscribers=settings.alpaca_stream_max_clients,
    )


async def get_quote_stream_hub() -> AlpacaQuoteStreamHub | None:
    return _get_quote_stream_hub_cached()


async def start_runtime_resources() -> None:
    hub = _get_quote_stream_hub_cached()
    if hub is not None:
        await hub.start()


async def stop_runtime_resources() -> None:
    hub = _get_quote_stream_hub_cached()
    if hub is not None:
        await hub.stop()
    if _get_provider_cached.cache_info().currsize:
        await _get_provider_cached().close()
    if _get_news_service_cached.cache_info().currsize:
        await _get_news_service_cached().close()
    if _get_event_service_cached.cache_info().currsize:
        await _get_event_service_cached().close()
    _get_quote_stream_hub_cached.cache_clear()
    _get_provider_cached.cache_clear()
    _get_news_service_cached.cache_clear()
    _get_event_service_cached.cache_clear()
