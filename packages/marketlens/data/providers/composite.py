from __future__ import annotations

from datetime import datetime
from typing import ClassVar

from marketlens.common.errors import ProviderUnavailableError
from marketlens.data.models import (
    CompanyProfile,
    HistorySeries,
    Instrument,
    InstrumentSearchResult,
    MarketMover,
    MarketOverview,
    MarketSection,
    NewsArticle,
    Quote,
)
from marketlens.data.providers.alpaca import AlpacaMarketDataClient
from marketlens.data.providers.tiingo import TiingoProvider


class CompositeMarketDataProvider:
    """Tiingo adjusted history combined with Alpaca IEX live data and news."""

    name = "Tiingo + Alpaca IEX"
    _overview_names: ClassVar[dict[str, str]] = {
        "SPY": "SPDR S&P 500 ETF Trust",
        "QQQ": "Invesco QQQ Trust",
        "DIA": "SPDR Dow Jones Industrial Average ETF",
        "IWM": "iShares Russell 2000 ETF",
        "GLD": "SPDR Gold Shares",
        "TLT": "iShares 20+ Year Treasury Bond ETF",
    }

    def __init__(self, history: TiingoProvider, live: AlpacaMarketDataClient) -> None:
        self.history = history
        self.live = live

    async def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        return await self.history.search_instruments(query)

    async def get_instrument(self, symbol: str) -> Instrument:
        return await self.history.get_instrument(symbol)

    async def get_quote(self, symbol: str) -> Quote:
        return await self.live.get_quote(symbol)

    async def get_history(
        self,
        symbol: str,
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HistorySeries:
        return await self.history.get_history(symbol, interval, start, end)

    async def get_company_profile(self, symbol: str) -> CompanyProfile:
        return await self.history.get_company_profile(symbol)

    async def get_benchmark(self, symbol: str = "SPY") -> HistorySeries:
        return await self.history.get_benchmark(symbol)

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
        return await self.live.get_news(symbol, limit)

    async def get_market_overview(self) -> MarketOverview:
        symbols = ["SPY", "QQQ", "DIA", "IWM", "GLD", "TLT"]
        quote_list = await self.live.get_quotes(symbols)
        quote_map = {quote.symbol: quote for quote in quote_list}
        spy = quote_map.get("SPY")
        if spy is None:
            raise ProviderUnavailableError("Alpaca overview did not include SPY")

        def selected(keys: list[str]) -> list[Quote]:
            return [quote_map[key] for key in keys if key in quote_map]

        ranked = sorted(quote_list, key=lambda quote: quote.percentage_change)
        movers = [
            MarketMover(
                symbol=quote.symbol,
                name=self._overview_names.get(quote.symbol, quote.symbol),
                price=quote.current_price,
                percentage_change=quote.percentage_change,
            )
            for quote in ranked
        ]
        return MarketOverview(
            indices=MarketSection(
                name="Major index ETF proxies",
                supported=True,
                quotes=selected(["SPY", "QQQ", "DIA", "IWM"]),
            ),
            fx=MarketSection(
                name="Foreign exchange",
                supported=False,
                reason="The live layer currently streams US equities through IEX.",
            ),
            commodities=MarketSection(
                name="Commodity ETF proxies",
                supported=True,
                reason="GLD is an ETF proxy, not spot gold.",
                quotes=selected(["GLD"]),
            ),
            yields=MarketSection(
                name="Government yield proxies",
                supported=True,
                reason="TLT is a duration-sensitive bond ETF, not a direct yield observation.",
                quotes=selected(["TLT"]),
            ),
            breadth=MarketSection(
                name="Market breadth",
                supported=False,
                reason="The free IEX feed does not represent consolidated-market breadth.",
            ),
            gainers=list(reversed(movers[-3:])),
            losers=movers[:3],
            risk_regime="unavailable",
            risk_score=0,
            news=[],
            status=spy.status,
        )

    async def close(self) -> None:
        await self.history.close()
        await self.live.close()
