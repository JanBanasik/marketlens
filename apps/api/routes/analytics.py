from typing import Annotated

from fastapi import APIRouter, Depends, Query
from marketlens.analytics.models import AnalyticsSnapshot
from marketlens.analytics.service import AnalyticsService
from marketlens.common.computation_cache import ComputationCache
from marketlens.data.providers.base import MarketDataProvider
from marketlens.insights.engine import InsightEngine
from marketlens.insights.models import InsightResponse

from apps.api.dependencies import (
    get_analytics_cache,
    get_analytics_service,
    get_insight_engine,
    get_insights_cache,
    get_provider,
)
from apps.api.routes.market import symbol_parameter

router = APIRouter(tags=["quantitative analytics"])


@router.get("/analytics/{symbol}", response_model=AnalyticsSnapshot)
async def analytics(
    symbol: str,
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
    cache: Annotated[ComputationCache[AnalyticsSnapshot], Depends(get_analytics_cache)],
    benchmark: str = "SPY",
    window: Annotated[int, Query(ge=60, le=1500)] = 252,
) -> AnalyticsSnapshot:
    history = await provider.get_history(symbol_parameter(symbol))
    benchmark_history = await provider.get_benchmark(symbol_parameter(benchmark))
    cache_key = ":".join(
        [
            provider.name,
            history.symbol,
            benchmark_history.symbol,
            history.status.latest_observation.isoformat(),
            str(len(history.bars)),
            str(history.bars[-1].close),
            str(window),
        ]
    )
    return cache.get_or_compute(
        cache_key, lambda: service.calculate(history, benchmark_history, window)
    )


@router.get("/insights/{symbol}", response_model=InsightResponse)
async def insights(
    symbol: str,
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
    engine: Annotated[InsightEngine, Depends(get_insight_engine)],
    cache: Annotated[ComputationCache[InsightResponse], Depends(get_insights_cache)],
    benchmark: str = "SPY",
) -> InsightResponse:
    history = await provider.get_history(symbol_parameter(symbol))
    benchmark_history = await provider.get_benchmark(symbol_parameter(benchmark))
    cache_key = ":".join(
        [
            provider.name,
            history.symbol,
            benchmark_history.symbol,
            history.status.latest_observation.isoformat(),
            str(len(history.bars)),
            str(history.bars[-1].close),
        ]
    )
    return cache.get_or_compute(cache_key, lambda: engine.generate(history, benchmark_history))
