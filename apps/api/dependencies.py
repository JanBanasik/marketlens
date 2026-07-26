from functools import lru_cache

from marketlens.analytics.models import AnalyticsSnapshot
from marketlens.analytics.service import AnalyticsService
from marketlens.common.computation_cache import ComputationCache
from marketlens.data.cache import CachedMarketDataProvider, MemoryTTLCache, ParquetHistoryCache
from marketlens.data.models import Quote
from marketlens.data.providers.alpha_vantage import AlphaVantageProvider
from marketlens.data.providers.base import MarketDataProvider
from marketlens.data.providers.mock import MockMarketDataProvider
from marketlens.insights.engine import InsightEngine
from marketlens.insights.models import InsightResponse
from marketlens.news.service import NewsService

from apps.api.settings import get_settings


@lru_cache
def _get_provider_cached() -> MarketDataProvider:
    settings = get_settings()
    if settings.provider == "alpha_vantage":
        if not settings.alpha_vantage_api_key:
            raise RuntimeError(
                "MARKETLENS_ALPHA_VANTAGE_API_KEY is required when provider=alpha_vantage"
            )
        raw_provider: MarketDataProvider = AlphaVantageProvider(settings.alpha_vantage_api_key)
    else:
        raw_provider = MockMarketDataProvider()
    return CachedMarketDataProvider(
        raw_provider,
        quote_cache=MemoryTTLCache[Quote](settings.quote_cache_ttl_seconds),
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
    return NewsService()


async def get_news_service() -> NewsService:
    return _get_news_service_cached()
