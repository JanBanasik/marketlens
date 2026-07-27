from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

import httpx
import structlog

from marketlens.common.errors import (
    InstrumentNotFoundError,
    InvalidIntervalError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
from marketlens.data.models import (
    AssetType,
    CompanyProfile,
    DataKind,
    HistorySeries,
    Instrument,
    InstrumentSearchResult,
    MarketDataStatus,
    MarketOverview,
    MarketSection,
    NewsArticle,
    OHLCVBar,
    Quote,
)

logger = structlog.get_logger(__name__)


class AlphaVantageProvider:
    """Alpha Vantage adapter using free-key-compatible end-of-day endpoints."""

    name = "Alpha Vantage"
    base_url = "https://www.alphavantage.co/query"

    def __init__(self, api_key: str, timeout_seconds: float = 15.0) -> None:
        if not api_key:
            raise ValueError("Alpha Vantage API key is required")
        self._api_key = api_key
        self._client = httpx.AsyncClient(timeout=timeout_seconds)

    async def _request(self, **params: str | int) -> dict[str, Any]:
        safe_params = {**params, "apikey": self._api_key}
        try:
            response = await self._client.get(self.base_url, params=safe_params)
            response.raise_for_status()
            payload: dict[str, Any] = response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning(
                "provider_request_failed", provider=self.name, function=params.get("function")
            )
            raise ProviderUnavailableError("Alpha Vantage request failed") from error
        note = str(payload.get("Note") or payload.get("Information") or "")
        if note:
            if "rate" in note.lower() or "frequency" in note.lower() or "limit" in note.lower():
                raise ProviderRateLimitError("Alpha Vantage rate limit reached")
            raise ProviderUnavailableError("Alpha Vantage did not return market data")
        if payload.get("Error Message"):
            raise InstrumentNotFoundError("Alpha Vantage did not recognize the symbol")
        return payload

    @staticmethod
    def _asset_type(value: str) -> AssetType:
        normalized = value.lower()
        if "etf" in normalized:
            return AssetType.ETF
        if "fund" in normalized:
            return AssetType.ETF
        return AssetType.EQUITY

    @staticmethod
    def _market_timestamp(date_value: str) -> datetime:
        # Daily endpoints provide a trading date, not an exchange-local close timestamp.
        return datetime.strptime(date_value[:10], "%Y-%m-%d").replace(tzinfo=UTC)

    def _status(self, timestamp: datetime) -> MarketDataStatus:
        return MarketDataStatus(
            source_id="alpha_vantage",
            source_url="https://www.alphavantage.co/",
            provider=self.name,
            latest_observation=timestamp,
            data_kind=DataKind.END_OF_DAY,
            exchange_timezone="Provider not reported",
        )

    async def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        payload = await self._request(function="SYMBOL_SEARCH", keywords=query)
        matches = payload.get("bestMatches", [])
        return [
            InstrumentSearchResult(
                symbol=item["1. symbol"],
                name=item["2. name"],
                exchange=item.get("4. region", "Unknown"),
                asset_type=self._asset_type(item.get("3. type", "Equity")),
                currency=item.get("8. currency", "USD"),
                timezone=item.get("7. timezone", "America/New_York"),
                match_score=float(item.get("9. matchScore", 0)),
            )
            for item in matches[:10]
        ]

    async def get_instrument(self, symbol: str) -> Instrument:
        matches = await self.search_instruments(symbol)
        normalized = symbol.upper()
        match = next((item for item in matches if item.symbol == normalized), None)
        if match is None:
            raise InstrumentNotFoundError(f"Instrument {normalized} was not found")
        return Instrument(**match.model_dump(exclude={"match_score"}))

    async def get_quote(self, symbol: str) -> Quote:
        payload = await self._request(function="GLOBAL_QUOTE", symbol=symbol.upper())
        item = payload.get("Global Quote") or {}
        if not item or not item.get("05. price"):
            raise InstrumentNotFoundError(f"Quote for {symbol.upper()} was not found")
        timestamp = self._market_timestamp(item["07. latest trading day"])
        percent = str(item.get("10. change percent", "0")).replace("%", "")
        return Quote(
            symbol=item.get("01. symbol", symbol.upper()),
            current_price=float(item["05. price"]),
            absolute_change=float(item.get("09. change", 0)),
            percentage_change=float(percent),
            open=float(item["02. open"]),
            high=float(item["03. high"]),
            low=float(item["04. low"]),
            previous_close=float(item["08. previous close"]),
            volume=int(item.get("06. volume", 0)),
            timestamp=timestamp,
            currency="USD",
            exchange="Provider-reported instrument",
            status=self._status(timestamp),
        )

    async def get_history(
        self,
        symbol: str,
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HistorySeries:
        if interval != "1d":
            raise InvalidIntervalError("Alpha Vantage adapter supports daily bars only")
        payload = await self._request(
            function="TIME_SERIES_DAILY", symbol=symbol.upper(), outputsize="compact"
        )
        raw_series = payload.get("Time Series (Daily)") or {}
        if not raw_series:
            raise InstrumentNotFoundError(f"History for {symbol.upper()} was not found")
        bars = []
        for date_value, item in raw_series.items():
            timestamp = self._market_timestamp(date_value)
            if (start is not None and timestamp < start) or (end is not None and timestamp > end):
                continue
            bars.append(
                OHLCVBar(
                    timestamp=timestamp,
                    open=float(item["1. open"]),
                    high=float(item["2. high"]),
                    low=float(item["3. low"]),
                    close=float(item["4. close"]),
                    adjusted_close=None,
                    volume=int(item["5. volume"]),
                )
            )
        bars.sort(key=lambda bar: bar.timestamp)
        if not bars:
            raise InstrumentNotFoundError(f"No history in requested range for {symbol.upper()}")
        return HistorySeries(
            symbol=symbol.upper(),
            interval=interval,
            bars=bars,
            status=self._status(bars[-1].timestamp),
        )

    async def get_company_profile(self, symbol: str) -> CompanyProfile:
        payload = await self._request(function="OVERVIEW", symbol=symbol.upper())
        if not payload.get("Symbol"):
            raise InstrumentNotFoundError(f"Profile for {symbol.upper()} was not found")
        history = await self.get_history(symbol)
        market_cap = payload.get("MarketCapitalization")
        employees = payload.get("FullTimeEmployees")
        return CompanyProfile(
            symbol=payload["Symbol"],
            name=payload.get("Name") or payload["Symbol"],
            description=payload.get("Description") or None,
            sector=payload.get("Sector") or None,
            industry=payload.get("Industry") or None,
            website=payload.get("OfficialSite") or None,
            market_cap=float(market_cap) if market_cap else None,
            employees=int(employees) if employees else None,
            status=history.status,
        )

    async def get_benchmark(self, symbol: str = "SPY") -> HistorySeries:
        return await self.get_history(symbol)

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
        params: dict[str, str | int] = {
            "function": "NEWS_SENTIMENT",
            "limit": min(limit, 50),
            "sort": "LATEST",
        }
        if symbol:
            params["tickers"] = symbol.upper()
        payload = await self._request(**params)
        articles = []
        for item in payload.get("feed", [])[:limit]:
            published = datetime.strptime(item["time_published"][:15], "%Y%m%dT%H%M%S").replace(
                tzinfo=UTC
            )
            url = item.get("url")
            if not url:
                continue
            articles.append(
                NewsArticle(
                    id=hashlib.sha256(url.encode()).hexdigest()[:20],
                    source_id="alpha_vantage",
                    title=item.get("title") or "Untitled article",
                    source=item.get("source") or "Unknown",
                    published_at=published,
                    url=url,
                    summary=item.get("summary") or None,
                    related_symbols=[
                        ticker["ticker"] for ticker in item.get("ticker_sentiment", [])
                    ],
                )
            )
        return articles

    async def get_market_overview(self) -> MarketOverview:
        unsupported = (
            "The free-key-compatible adapter avoids multiple quote calls for overview sections; "
            "open a security directly or use the synthetic provider for the complete demo."
        )

        def unsupported_section(name: str) -> MarketSection:
            return MarketSection(name=name, supported=False, reason=unsupported)

        benchmark_quote = await self.get_quote("SPY")
        return MarketOverview(
            indices=MarketSection(
                name="Major index proxies",
                supported=True,
                reason="SPY is an ETF proxy; additional overview calls are rate-limited.",
                quotes=[benchmark_quote],
            ),
            fx=unsupported_section("Foreign exchange"),
            commodities=unsupported_section("Commodities"),
            yields=unsupported_section("Government yields"),
            breadth=unsupported_section("Market breadth"),
            gainers=[],
            losers=[],
            risk_regime="unavailable",
            risk_score=0,
            news=await self.get_news(limit=10),
            status=benchmark_quote.status,
        )

    async def close(self) -> None:
        await self._client.aclose()
