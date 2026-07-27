import asyncio
import re
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from marketlens.data.models import (
    CompanyProfile,
    HistorySeries,
    Instrument,
    InstrumentSearchResult,
    MarketOverview,
    Quote,
)
from marketlens.data.providers.base import MarketDataProvider
from marketlens.news.service import NewsService

from apps.api.dependencies import get_news_service, get_provider
from apps.api.schemas import NewsResponse

router = APIRouter(tags=["market data"])
_SYMBOL_PATTERN = re.compile(r"^[A-Za-z0-9.^=_-]{1,15}$")


def symbol_parameter(symbol: str) -> str:
    if not _SYMBOL_PATTERN.fullmatch(symbol):
        raise HTTPException(status_code=422, detail="Invalid symbol")
    return symbol.upper()


@router.get("/instruments/search", response_model=list[InstrumentSearchResult])
async def search_instruments(
    query: Annotated[str, Query(min_length=1, max_length=80)],
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
) -> list[InstrumentSearchResult]:
    return await provider.search_instruments(query)


@router.get("/instruments/{symbol}", response_model=Instrument)
async def instrument(
    symbol: str, provider: Annotated[MarketDataProvider, Depends(get_provider)]
) -> Instrument:
    return await provider.get_instrument(symbol_parameter(symbol))


@router.get("/profiles/{symbol}", response_model=CompanyProfile)
async def company_profile(
    symbol: str, provider: Annotated[MarketDataProvider, Depends(get_provider)]
) -> CompanyProfile:
    return await provider.get_company_profile(symbol_parameter(symbol))


@router.get("/quotes/{symbol}", response_model=Quote)
async def quote(
    symbol: str, provider: Annotated[MarketDataProvider, Depends(get_provider)]
) -> Quote:
    return await provider.get_quote(symbol_parameter(symbol))


@router.get("/history/{symbol}", response_model=HistorySeries)
async def history(
    symbol: str,
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
    interval: Annotated[str, Query(pattern="^(1d)$")] = "1d",
    start: datetime | None = None,
    end: datetime | None = None,
) -> HistorySeries:
    return await provider.get_history(symbol_parameter(symbol), interval, start, end)


@router.get("/market/overview", response_model=MarketOverview)
async def overview(
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
    service: Annotated[NewsService, Depends(get_news_service)],
) -> MarketOverview:
    data, articles = await asyncio.gather(
        provider.get_market_overview(), service.latest(provider, limit=10)
    )
    return data.model_copy(update={"news": articles})


@router.get("/news", response_model=NewsResponse)
async def news(
    provider: Annotated[MarketDataProvider, Depends(get_provider)],
    service: Annotated[NewsService, Depends(get_news_service)],
    symbol: str | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> NewsResponse:
    normalized = symbol_parameter(symbol) if symbol else None
    articles = await service.latest(provider, normalized, limit)
    return NewsResponse(
        articles=articles,
        available=bool(articles),
        message=None if articles else "No verified market news is available for this selection.",
    )
