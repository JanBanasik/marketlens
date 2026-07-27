from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx
import structlog

from marketlens.common.errors import (
    InstrumentNotFoundError,
    ProviderEntitlementError,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
from marketlens.data.models import DataKind, MarketDataStatus, NewsArticle, Quote

logger = structlog.get_logger(__name__)


class AlpacaMarketDataClient:
    """Normalized REST boundary for Alpaca's free IEX snapshots and market news."""

    name = "Alpaca IEX"
    base_url = "https://data.alpaca.markets"
    exchange_timezone = "America/New_York"

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        timeout_seconds: float = 15.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("Alpaca API key and secret are required")
        self._auth_headers = {
            "APCA-API-KEY-ID": api_key,
            "APCA-API-SECRET-KEY": api_secret,
        }
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(base_url=self.base_url, timeout=timeout_seconds)

    async def _request(
        self, path: str, *, params: dict[str, str | int | bool] | None = None
    ) -> object:
        try:
            response = await self._client.get(path, params=params, headers=self._auth_headers)
        except httpx.HTTPError as error:
            logger.warning("provider_request_failed", provider=self.name, endpoint=path)
            raise ProviderUnavailableError("Alpaca request failed") from error
        if response.status_code == 429:
            raise ProviderRateLimitError("Alpaca rate limit reached")
        if response.status_code == 404:
            raise InstrumentNotFoundError("Alpaca did not recognize the requested instrument")
        if response.status_code == 403:
            raise ProviderEntitlementError("Alpaca account is not entitled to the requested feed")
        if response.status_code == 401:
            raise ProviderUnavailableError("Alpaca rejected the configured credentials")
        try:
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("provider_response_invalid", provider=self.name, endpoint=path)
            raise ProviderUnavailableError("Alpaca returned an invalid response") from error

    @staticmethod
    def _datetime(value: str) -> datetime:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    def _status(self, timestamp: datetime) -> MarketDataStatus:
        return MarketDataStatus(
            source_id="alpaca",
            source_url="https://alpaca.markets/data",
            provider=self.name,
            latest_observation=timestamp,
            data_kind=DataKind.REAL_TIME,
            exchange_timezone=self.exchange_timezone,
        )

    @staticmethod
    def _mapping(payload: object) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ProviderUnavailableError("Alpaca returned an unexpected response shape")
        return payload

    def _quote_from_snapshot(self, symbol: str, snapshot: dict[str, Any]) -> Quote:
        trade = snapshot.get("latestTrade") or {}
        quote = snapshot.get("latestQuote") or {}
        daily = snapshot.get("dailyBar") or {}
        previous_daily = snapshot.get("prevDailyBar") or {}
        if not all(isinstance(item, dict) for item in (trade, quote, daily, previous_daily)):
            raise ProviderUnavailableError("Alpaca snapshot response was incomplete")

        bid = quote.get("bp")
        ask = quote.get("ap")
        midpoint = (float(bid) + float(ask)) / 2 if bid is not None and ask is not None else None
        current_value = trade.get("p") or midpoint or daily.get("c")
        timestamp_value = trade.get("t") or quote.get("t") or daily.get("t")
        if current_value is None or not timestamp_value:
            raise ProviderUnavailableError("Alpaca snapshot did not include a current price")

        current = float(current_value)
        previous = float(previous_daily.get("c") or current)
        change = current - previous
        timestamp = self._datetime(str(timestamp_value))
        return Quote(
            symbol=symbol.upper(),
            current_price=current,
            absolute_change=change,
            percentage_change=0 if previous == 0 else change / previous * 100,
            open=float(daily.get("o") or current),
            high=float(daily.get("h") or current),
            low=float(daily.get("l") or current),
            previous_close=previous,
            volume=int(float(daily.get("v") or 0)),
            timestamp=timestamp,
            currency="USD",
            exchange="IEX single-exchange feed",
            status=self._status(timestamp),
        )

    async def get_quotes(self, symbols: list[str]) -> list[Quote]:
        normalized = list(dict.fromkeys(symbol.strip().upper() for symbol in symbols if symbol))
        if not normalized:
            return []
        payload = self._mapping(
            await self._request(
                "/v2/stocks/snapshots",
                params={"symbols": ",".join(normalized), "feed": "iex"},
            )
        )
        quotes = [
            self._quote_from_snapshot(symbol, snapshot)
            for symbol, snapshot in payload.items()
            if symbol in normalized and isinstance(snapshot, dict)
        ]
        if not quotes:
            raise InstrumentNotFoundError("No Alpaca IEX quotes were available")
        return quotes

    async def get_quote(self, symbol: str) -> Quote:
        normalized = symbol.strip().upper()
        quotes = await self.get_quotes([normalized])
        match = next((quote for quote in quotes if quote.symbol == normalized), None)
        if match is None:
            raise InstrumentNotFoundError(f"Quote for {normalized} was not found")
        return match

    async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
        params: dict[str, str | int | bool] = {
            "limit": min(limit, 50),
            "sort": "desc",
            "include_content": False,
        }
        if symbol:
            params["symbols"] = symbol.upper()
        payload = self._mapping(await self._request("/v1beta1/news", params=params))
        raw_articles = payload.get("news") or []
        if not isinstance(raw_articles, list):
            raise ProviderUnavailableError("Alpaca news response was malformed")
        articles: list[NewsArticle] = []
        for item in raw_articles:
            if not isinstance(item, dict) or not item.get("url") or not item.get("created_at"):
                continue
            articles.append(
                NewsArticle(
                    id=f"alpaca-{item.get('id') or item['url']}",
                    source_id="alpaca",
                    title=str(item.get("headline") or "Untitled article"),
                    source=str(item.get("source") or "Unknown"),
                    published_at=self._datetime(str(item["created_at"])),
                    url=str(item["url"]),
                    summary=str(item.get("summary") or "") or None,
                    related_symbols=[str(value).upper() for value in item.get("symbols", [])],
                )
            )
        return articles[:limit]

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
