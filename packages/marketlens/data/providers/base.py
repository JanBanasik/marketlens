from datetime import datetime
from typing import Protocol, runtime_checkable

from marketlens.data.models import (
    CompanyProfile,
    HistorySeries,
    Instrument,
    InstrumentSearchResult,
    MarketOverview,
    NewsArticle,
    Quote,
)


@runtime_checkable
class MarketDataProvider(Protocol):
    name: str

    async def search_instruments(self, query: str) -> list[InstrumentSearchResult]: ...

    async def get_instrument(self, symbol: str) -> Instrument: ...

    async def get_quote(self, symbol: str) -> Quote: ...

    async def get_history(
        self,
        symbol: str,
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HistorySeries: ...

    async def get_company_profile(self, symbol: str) -> CompanyProfile: ...

    async def get_benchmark(self, symbol: str = "SPY") -> HistorySeries: ...

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]: ...

    async def get_market_overview(self) -> MarketOverview: ...
