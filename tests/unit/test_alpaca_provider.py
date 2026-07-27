from datetime import UTC, datetime

import httpx
import pytest
from marketlens.common.errors import ProviderEntitlementError, ProviderRateLimitError
from marketlens.data.models import DataKind
from marketlens.data.providers.alpaca import AlpacaMarketDataClient


def _client(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler, base_url="https://data.alpaca.test")


def _snapshot(symbol: str, price: float) -> dict[str, object]:
    return {
        "symbol": symbol,
        "dailyBar": {
            "t": "2026-07-27T04:00:00Z",
            "o": price - 2,
            "h": price + 3,
            "l": price - 4,
            "c": price - 0.5,
            "v": 1_003_407,
        },
        "latestQuote": {
            "t": "2026-07-27T16:58:12.432910433Z",
            "bp": price - 0.01,
            "ap": price + 0.01,
        },
        "latestTrade": {"t": "2026-07-27T16:58:11.859037607Z", "p": price},
        "prevDailyBar": {"t": "2026-07-24T04:00:00Z", "c": price - 3},
    }


@pytest.mark.asyncio
async def test_alpaca_maps_batched_iex_snapshots_without_exposing_credentials() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["APCA-API-KEY-ID"] == "test-key"
        assert request.headers["APCA-API-SECRET-KEY"] == "test-secret"
        assert "key" not in request.url.params
        assert request.url.path == "/v2/stocks/snapshots"
        assert request.url.params["symbols"] == "AAPL,SPY"
        assert request.url.params["feed"] == "iex"
        return httpx.Response(
            200,
            json={"AAPL": _snapshot("AAPL", 336.51), "SPY": _snapshot("SPY", 737.06)},
        )

    client = _client(httpx.MockTransport(handler))
    provider = AlpacaMarketDataClient("test-key", "test-secret", client=client)
    try:
        quotes = await provider.get_quotes(["AAPL", "SPY", "AAPL"])
        assert [quote.symbol for quote in quotes] == ["AAPL", "SPY"]
        assert quotes[0].current_price == pytest.approx(336.51)
        assert quotes[0].absolute_change == pytest.approx(3)
        assert quotes[0].volume == 1_003_407
        assert quotes[0].status.data_kind is DataKind.REAL_TIME
        assert quotes[0].timestamp == datetime(2026, 7, 27, 16, 58, 11, 859037, tzinfo=UTC)
        assert quotes[0].exchange == "IEX single-exchange feed"
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_alpaca_uses_quote_midpoint_when_latest_trade_is_missing() -> None:
    snapshot = _snapshot("AAPL", 100)
    snapshot["latestTrade"] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"AAPL": snapshot})

    client = _client(httpx.MockTransport(handler))
    provider = AlpacaMarketDataClient("test-key", "test-secret", client=client)
    try:
        quote = await provider.get_quote("AAPL")
        assert quote.current_price == pytest.approx(100)
        assert quote.timestamp == datetime(2026, 7, 27, 16, 58, 12, 432910, tzinfo=UTC)
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_alpaca_maps_news_without_copying_full_article_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1beta1/news"
        assert request.url.params["symbols"] == "AAPL"
        assert request.url.params["include_content"] == "false"
        return httpx.Response(
            200,
            json={
                "news": [
                    {
                        "id": 123,
                        "headline": "Apple publishes an update",
                        "source": "Example Wire",
                        "created_at": "2026-07-27T15:30:00Z",
                        "url": "https://example.com/apple-update",
                        "summary": "A concise licensed summary.",
                        "content": "This full body must not enter the normalized model.",
                        "symbols": ["AAPL"],
                    }
                ]
            },
        )

    client = _client(httpx.MockTransport(handler))
    provider = AlpacaMarketDataClient("test-key", "test-secret", client=client)
    try:
        articles = await provider.get_news("aapl", 5)
        assert articles[0].id == "alpaca-123"
        assert articles[0].summary == "A concise licensed summary."
        assert "full body" not in articles[0].model_dump_json()
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_alpaca_maps_rate_limits_and_sanitizes_entitlement_failures() -> None:
    responses = iter(
        [
            httpx.Response(429, json={"message": "upstream diagnostic"}),
            httpx.Response(403, json={"message": "credential detail"}),
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        return next(responses)

    client = _client(httpx.MockTransport(handler))
    provider = AlpacaMarketDataClient("test-key", "test-secret", client=client)
    try:
        with pytest.raises(ProviderRateLimitError, match="Alpaca rate limit reached"):
            await provider.get_quote("AAPL")
        with pytest.raises(ProviderEntitlementError, match="not entitled") as error:
            await provider.get_news("AAPL")
        assert "credential detail" not in str(error.value)
    finally:
        await client.aclose()
