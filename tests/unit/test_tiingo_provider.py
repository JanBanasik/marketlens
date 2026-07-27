from datetime import UTC, datetime

import httpx
import pytest
from marketlens.common.errors import ProviderRateLimitError
from marketlens.data.models import AssetType, DataKind
from marketlens.data.providers.tiingo import TiingoProvider


def _client(handler: httpx.MockTransport) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=handler, base_url="https://api.tiingo.test")


def _quote_payload(symbol: str, price: float) -> dict[str, object]:
    return {
        "ticker": symbol,
        "timestamp": "2026-07-27T12:33:19.030985450-04:00",
        "tngoLast": price,
        "last": None,
        "mid": None,
        "open": price - 1,
        "high": price + 2,
        "low": price - 2,
        "prevClose": price - 2,
        "volume": 733515.0,
    }


@pytest.mark.asyncio
async def test_tiingo_maps_search_metadata_quotes_and_adjusted_history() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Token test-key"
        assert "token" not in request.url.params
        if request.url.path == "/tiingo/utilities/search":
            assert request.url.params["query"] == "apple"
            return httpx.Response(
                200,
                json=[
                    {
                        "ticker": "AAPL",
                        "name": "Apple Canada duplicate",
                        "assetType": "Stock",
                        "countryCode": "CA",
                        "isActive": True,
                    },
                    {
                        "ticker": "AAPL",
                        "name": "Apple Inc",
                        "assetType": "Stock",
                        "countryCode": "US",
                        "isActive": True,
                    },
                    {
                        "ticker": "OLD",
                        "name": "Old Apple",
                        "assetType": "Stock",
                        "countryCode": "US",
                        "isActive": False,
                    },
                ],
            )
        if request.url.path == "/iex/AAPL":
            return httpx.Response(200, json=[_quote_payload("AAPL", 337.56)])
        if request.url.path == "/tiingo/daily/AAPL/prices":
            assert "startDate" in request.url.params
            return httpx.Response(
                200,
                json=[
                    {
                        "date": "2026-07-24T00:00:00.000Z",
                        "open": 334.0,
                        "high": 338.0,
                        "low": 333.0,
                        "close": 337.0,
                        "adjClose": 336.5,
                        "volume": 1000,
                    },
                    {
                        "date": "2026-07-23T00:00:00.000Z",
                        "open": 330.0,
                        "high": 335.0,
                        "low": 329.0,
                        "close": 334.0,
                        "adjClose": 333.5,
                        "volume": 900,
                    },
                ],
            )
        raise AssertionError(f"Unexpected request: {request.url}")

    client = _client(httpx.MockTransport(handler))
    provider = TiingoProvider("test-key", history_years=3, client=client)
    try:
        search = await provider.search_instruments("apple")
        assert [(item.symbol, item.name) for item in search] == [("AAPL", "Apple Inc")]
        assert search[0].asset_type is AssetType.EQUITY

        quote = await provider.get_quote("aapl")
        assert quote.current_price == pytest.approx(337.56)
        assert quote.percentage_change == pytest.approx((337.56 - 335.56) / 335.56 * 100)
        assert quote.status.data_kind is DataKind.REAL_TIME
        assert quote.timestamp == datetime(2026, 7, 27, 16, 33, 19, 30985, tzinfo=UTC)

        history = await provider.get_history("aapl")
        assert [bar.timestamp.day for bar in history.bars] == [23, 24]
        assert history.bars[-1].close == 337.0
        assert history.bars[-1].adjusted_close == 336.5
        assert history.status.data_kind is DataKind.END_OF_DAY
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_tiingo_profile_and_instrument_use_eod_metadata() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/tiingo/daily/SPY":
            return httpx.Response(
                200,
                json={
                    "ticker": "SPY",
                    "name": "SPDR S&P 500 ETF Trust",
                    "description": "An exchange-traded fund.",
                    "exchangeCode": "NYSE ARCA",
                    "startDate": "1993-01-29",
                    "endDate": "2026-07-24",
                },
            )
        if request.url.path == "/tiingo/utilities/search":
            assert request.url.params["query"] == "SPY"
            return httpx.Response(
                200,
                json=[
                    {
                        "ticker": "SPY",
                        "name": "SPDR S&P 500 ETF Trust",
                        "assetType": "ETF",
                        "countryCode": "US",
                        "isActive": True,
                    }
                ],
            )
        raise AssertionError(f"Unexpected request: {request.url}")

    client = _client(httpx.MockTransport(handler))
    provider = TiingoProvider("test-key", client=client)
    try:
        instrument = await provider.get_instrument("spy")
        profile = await provider.get_company_profile("spy")
        assert instrument.asset_type is AssetType.ETF
        assert instrument.exchange == "NYSE ARCA"
        assert profile.description == "An exchange-traded fund."
        assert profile.status.latest_observation == datetime(2026, 7, 24, tzinfo=UTC)
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_tiingo_treats_unentitled_news_as_stable_empty_capability() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(403, json={"detail": "Plan does not include news"})

    client = _client(httpx.MockTransport(handler))
    provider = TiingoProvider("test-key", client=client)
    try:
        assert await provider.get_news("AAPL") == []
        assert await provider.get_news("AAPL") == []
        assert calls == 1
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_tiingo_does_not_confuse_an_empty_news_result_with_missing_entitlement() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(200, json=[])
        return httpx.Response(
            200,
            json=[
                {
                    "id": 42,
                    "title": "Example",
                    "source": "example.com",
                    "publishedDate": "2026-07-27T12:00:00Z",
                    "url": "https://example.com/article",
                    "description": "Summary",
                    "tickers": ["AAPL"],
                }
            ],
        )

    client = _client(httpx.MockTransport(handler))
    provider = TiingoProvider("test-key", client=client)
    try:
        assert await provider.get_news("AAPL") == []
        articles = await provider.get_news("AAPL")
        assert articles[0].title == "Example"
        assert calls == 2
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_tiingo_overview_batches_quotes_and_marks_unsupported_sections() -> None:
    requested_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_paths.append(request.url.path)
        if request.url.path.startswith("/iex/"):
            symbols = request.url.path.removeprefix("/iex/").split(",")
            return httpx.Response(
                200,
                json=[_quote_payload(symbol, 100 + index) for index, symbol in enumerate(symbols)],
            )
        if request.url.path == "/tiingo/news":
            return httpx.Response(403, json={"detail": "Plan does not include news"})
        raise AssertionError(f"Unexpected request: {request.url}")

    client = _client(httpx.MockTransport(handler))
    provider = TiingoProvider("test-key", client=client)
    try:
        overview = await provider.get_market_overview()
        assert len(overview.indices.quotes) == 4
        assert overview.commodities.quotes[0].symbol == "GLD"
        assert overview.fx.supported is False
        assert overview.breadth.reason
        assert sum(path.startswith("/iex/") for path in requested_paths) == 1
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_tiingo_maps_rate_limit_without_leaking_provider_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"detail": "secret upstream diagnostic"})

    client = _client(httpx.MockTransport(handler))
    provider = TiingoProvider("test-key", client=client)
    try:
        with pytest.raises(ProviderRateLimitError, match="Tiingo rate limit reached"):
            await provider.get_quote("AAPL")
    finally:
        await client.aclose()
