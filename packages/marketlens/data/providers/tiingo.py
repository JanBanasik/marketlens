from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar

import httpx
import structlog

from marketlens.common.errors import (
    InstrumentNotFoundError,
    InvalidIntervalError,
    ProviderEntitlementError,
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
    MarketMover,
    MarketOverview,
    MarketSection,
    NewsArticle,
    OHLCVBar,
    Quote,
)

logger = structlog.get_logger(__name__)
_SAFE_SYMBOL = re.compile(r"^[A-Z0-9.^=_-]{1,15}$")
_FORBIDDEN = object()


class TiingoProvider:
    """Tiingo adapter for adjusted EOD history and derived IEX quotes."""

    name = "Tiingo"
    base_url = "https://api.tiingo.com"
    exchange_timezone = "America/New_York"
    _overview_names: ClassVar[dict[str, str]] = {
        "SPY": "SPDR S&P 500 ETF Trust",
        "QQQ": "Invesco QQQ Trust",
        "DIA": "SPDR Dow Jones Industrial Average ETF",
        "IWM": "iShares Russell 2000 ETF",
        "GLD": "SPDR Gold Shares",
        "TLT": "iShares 20+ Year Treasury Bond ETF",
    }

    def __init__(
        self,
        api_key: str,
        timeout_seconds: float = 15.0,
        history_years: int = 10,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("Tiingo API key is required")
        if history_years < 3:
            raise ValueError("Tiingo history window must be at least three years")
        self._history_years = history_years
        self._news_available: bool | None = None
        self._owns_client = client is None
        self._auth_headers = {"Authorization": f"Token {api_key}"}
        self._client = client or httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout_seconds,
        )

    async def _request(
        self,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        forbidden_as_empty: bool = False,
    ) -> object:
        try:
            response = await self._client.get(path, params=params, headers=self._auth_headers)
        except httpx.HTTPError as error:
            logger.warning("provider_request_failed", provider=self.name, endpoint=path)
            raise ProviderUnavailableError("Tiingo request failed") from error
        if response.status_code == 429:
            raise ProviderRateLimitError("Tiingo rate limit reached")
        if response.status_code == 404:
            raise InstrumentNotFoundError("Tiingo did not recognize the requested instrument")
        if response.status_code == 403 and forbidden_as_empty:
            return _FORBIDDEN
        if response.status_code == 403:
            raise ProviderEntitlementError("Tiingo plan does not include the requested data")
        if response.status_code == 401:
            raise ProviderUnavailableError("Tiingo rejected the configured credentials")
        try:
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("provider_response_invalid", provider=self.name, endpoint=path)
            raise ProviderUnavailableError("Tiingo returned an invalid response") from error

    @staticmethod
    def _datetime(value: str) -> datetime:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    @staticmethod
    def _asset_type(value: str) -> AssetType:
        normalized = value.lower()
        if "etf" in normalized or "fund" in normalized:
            return AssetType.ETF
        return AssetType.EQUITY

    def _status(self, timestamp: datetime, kind: DataKind) -> MarketDataStatus:
        return MarketDataStatus(
            source_id="tiingo",
            source_url="https://www.tiingo.com/",
            provider=self.name,
            latest_observation=timestamp,
            data_kind=kind,
            exchange_timezone=self.exchange_timezone,
        )

    @staticmethod
    def _symbol(value: str) -> str:
        normalized = value.strip().upper()
        if not _SAFE_SYMBOL.fullmatch(normalized):
            raise InstrumentNotFoundError("Tiingo did not recognize the requested instrument")
        return normalized

    @staticmethod
    def _dict_list(payload: object) -> list[dict[str, Any]]:
        if not isinstance(payload, list):
            raise ProviderUnavailableError("Tiingo returned an unexpected response shape")
        return [item for item in payload if isinstance(item, dict)]

    async def search_instruments(self, query: str) -> list[InstrumentSearchResult]:
        normalized_query = query.strip().upper()
        if not normalized_query:
            return []
        payload = await self._request("/tiingo/utilities/search", params={"query": query.strip()})
        candidates: dict[str, InstrumentSearchResult] = {}
        for item in self._dict_list(payload):
            if item.get("isActive") is False or item.get("countryCode") not in {None, "US"}:
                continue
            symbol = str(item.get("ticker") or "").upper()
            name = str(item.get("name") or symbol)
            if not symbol:
                continue
            score = (
                1.0
                if symbol == normalized_query
                else 0.9
                if symbol.startswith(normalized_query)
                else 0.75
                if normalized_query in name.upper()
                else 0.6
            )
            result = InstrumentSearchResult(
                symbol=symbol,
                name=name,
                exchange="US / Tiingo",
                asset_type=self._asset_type(str(item.get("assetType") or "Stock")),
                currency="USD",
                timezone=self.exchange_timezone,
                match_score=score,
            )
            existing = candidates.get(symbol)
            if existing is None or result.match_score > existing.match_score:
                candidates[symbol] = result
        return sorted(candidates.values(), key=lambda item: (-item.match_score, item.symbol))[:10]

    async def _metadata(self, symbol: str) -> dict[str, Any]:
        normalized = self._symbol(symbol)
        payload = await self._request(f"/tiingo/daily/{normalized}")
        if not isinstance(payload, dict) or not payload.get("ticker"):
            raise InstrumentNotFoundError(f"Instrument {symbol.upper()} was not found")
        return payload

    async def get_instrument(self, symbol: str) -> Instrument:
        normalized = self._symbol(symbol)
        metadata = await self._metadata(normalized)
        matches = await self.search_instruments(normalized)
        match = next((item for item in matches if item.symbol == normalized), None)
        return Instrument(
            symbol=normalized,
            name=str(metadata.get("name") or normalized),
            exchange=str(metadata.get("exchangeCode") or "Tiingo"),
            asset_type=match.asset_type if match else AssetType.EQUITY,
            currency="USD",
            timezone=self.exchange_timezone,
        )

    def _quote_from_item(self, item: dict[str, Any]) -> Quote:
        symbol = str(item.get("ticker") or "").upper()
        current_value = item.get("tngoLast") or item.get("last") or item.get("mid")
        timestamp_value = item.get("timestamp")
        if not symbol or current_value is None or not timestamp_value:
            raise ProviderUnavailableError("Tiingo quote response was incomplete")
        current = float(current_value)
        previous = float(item.get("prevClose") or current)
        change = current - previous
        timestamp = self._datetime(str(timestamp_value))
        return Quote(
            symbol=symbol,
            current_price=current,
            absolute_change=change,
            percentage_change=0 if previous == 0 else change / previous * 100,
            open=float(item.get("open") or current),
            high=float(item.get("high") or current),
            low=float(item.get("low") or current),
            previous_close=previous,
            volume=int(float(item.get("volume") or 0)),
            timestamp=timestamp,
            currency="USD",
            exchange="Tiingo derived US equity feed",
            status=self._status(timestamp, DataKind.REAL_TIME),
        )

    async def _quotes(self, symbols: list[str]) -> list[Quote]:
        normalized = [self._symbol(symbol) for symbol in symbols]
        payload = await self._request(f"/iex/{','.join(normalized)}")
        quotes = [self._quote_from_item(item) for item in self._dict_list(payload)]
        if not quotes:
            raise InstrumentNotFoundError("No Tiingo quotes were available")
        return quotes

    async def get_quote(self, symbol: str) -> Quote:
        normalized = self._symbol(symbol)
        quotes = await self._quotes([normalized])
        match = next((quote for quote in quotes if quote.symbol == normalized), None)
        if match is None:
            raise InstrumentNotFoundError(f"Quote for {normalized} was not found")
        return match

    async def get_history(
        self,
        symbol: str,
        interval: str = "1d",
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> HistorySeries:
        if interval != "1d":
            raise InvalidIntervalError("Tiingo adapter supports daily bars only")
        normalized = self._symbol(symbol)
        default_start = datetime.now(UTC) - timedelta(days=366 * self._history_years)
        params: dict[str, str | int] = {"startDate": (start or default_start).date().isoformat()}
        if end is not None:
            params["endDate"] = end.date().isoformat()
        payload = await self._request(f"/tiingo/daily/{normalized}/prices", params=params)
        items = self._dict_list(payload)
        bars: list[OHLCVBar] = []
        for item in items:
            try:
                timestamp = self._datetime(str(item["date"]))
                if (start is not None and timestamp < start) or (
                    end is not None and timestamp > end
                ):
                    continue
                adjusted_close = item.get("adjClose")
                bars.append(
                    OHLCVBar(
                        timestamp=timestamp,
                        open=float(item["open"]),
                        high=float(item["high"]),
                        low=float(item["low"]),
                        close=float(item["close"]),
                        adjusted_close=(
                            float(adjusted_close) if adjusted_close is not None else None
                        ),
                        volume=int(float(item.get("volume") or 0)),
                    )
                )
            except (KeyError, TypeError, ValueError):
                continue
        bars.sort(key=lambda bar: bar.timestamp)
        if not bars:
            if items:
                raise ProviderUnavailableError("Tiingo history response contained no valid bars")
            raise InstrumentNotFoundError(f"No history was found for {normalized}")
        return HistorySeries(
            symbol=normalized,
            interval=interval,
            bars=bars,
            status=self._status(bars[-1].timestamp, DataKind.END_OF_DAY),
        )

    async def get_company_profile(self, symbol: str) -> CompanyProfile:
        normalized = self._symbol(symbol)
        metadata = await self._metadata(normalized)
        end_date = metadata.get("endDate")
        if not end_date:
            raise ProviderUnavailableError("Tiingo profile did not include an observation date")
        timestamp = self._datetime(str(end_date))
        return CompanyProfile(
            symbol=normalized,
            name=str(metadata.get("name") or normalized),
            description=str(metadata.get("description") or "") or None,
            status=self._status(timestamp, DataKind.END_OF_DAY),
        )

    async def get_benchmark(self, symbol: str = "SPY") -> HistorySeries:
        return await self.get_history(symbol)

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
        if self._news_available is False:
            return []
        params: dict[str, str | int] = {"limit": min(limit, 50)}
        if symbol:
            params["tickers"] = symbol.upper()
        payload = await self._request("/tiingo/news", params=params, forbidden_as_empty=True)
        if payload is _FORBIDDEN:
            self._news_available = False
            return []
        items = self._dict_list(payload)
        self._news_available = True
        articles: list[NewsArticle] = []
        for item in items:
            url = item.get("url")
            published = item.get("publishedDate")
            if not url or not published:
                continue
            articles.append(
                NewsArticle(
                    id=str(item.get("id") or url),
                    source_id="tiingo",
                    title=str(item.get("title") or "Untitled article"),
                    source=str(item.get("source") or "Unknown"),
                    published_at=self._datetime(str(published)),
                    url=str(url),
                    summary=str(item.get("description") or "") or None,
                    related_symbols=[str(value).upper() for value in item.get("tickers", [])],
                )
            )
        return articles[:limit]

    async def get_market_overview(self) -> MarketOverview:
        symbols = ["SPY", "QQQ", "DIA", "IWM", "GLD", "TLT"]
        quote_list = await self._quotes(symbols)
        quote_map = {quote.symbol: quote for quote in quote_list}
        spy = quote_map.get("SPY")
        if spy is None:
            raise ProviderUnavailableError("Tiingo overview did not include SPY")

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
                reason="The Tiingo equity adapter does not mix FX feed entitlements.",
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
                reason="Tiingo's equity quote endpoint does not provide constituent breadth.",
            ),
            gainers=list(reversed(movers[-3:])),
            losers=movers[:3],
            risk_regime="unavailable",
            risk_score=0,
            news=await self.get_news(limit=10),
            status=spy.status,
        )

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
