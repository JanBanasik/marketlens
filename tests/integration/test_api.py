import asyncio
from pathlib import Path

import httpx
import pytest
from marketlens.common.errors import ProviderEntitlementError, ProviderUnavailableError
from marketlens.data.cache import CachedMarketDataProvider, MemoryTTLCache, ParquetHistoryCache
from marketlens.data.models import Quote
from marketlens.data.providers.base import MarketDataProvider
from marketlens.data.providers.mock import MockMarketDataProvider
from marketlens.events import EventService, MockMarketEventSource
from marketlens.news.service import NewsService

from apps.api.dependencies import get_event_service, get_news_service, get_provider
from apps.api.main import app


@pytest.fixture
def provider(tmp_path: Path) -> CachedMarketDataProvider:
    return CachedMarketDataProvider(
        MockMarketDataProvider(),
        MemoryTTLCache[Quote](60),
        ParquetHistoryCache(tmp_path / "history", 3600),
    )


def api_get(provider: MarketDataProvider, path: str) -> httpx.Response:
    async def override_provider() -> MarketDataProvider:
        return provider

    async def override_news_service() -> NewsService:
        return NewsService()

    async def override_event_service() -> EventService:
        return EventService([MockMarketEventSource()])

    app.dependency_overrides[get_provider] = override_provider
    app.dependency_overrides[get_news_service] = override_news_service
    app.dependency_overrides[get_event_service] = override_event_service

    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(path)

    try:
        return asyncio.run(request())
    finally:
        app.dependency_overrides.clear()


def test_mock_provider_to_analytics_and_insights(
    provider: CachedMarketDataProvider,
) -> None:
    analytics = api_get(provider, "/api/v1/analytics/AAPL?benchmark=SPY")
    assert analytics.status_code == 200
    assert analytics.json()["observation_count"] == 1500
    assert analytics.json()["status"]["synthetic"] is True

    insights = api_get(provider, "/api/v1/insights/AAPL?benchmark=SPY")
    assert insights.status_code == 200
    assert len(insights.json()["insights"]) == 10
    assert {item["insight_type"] for item in insights.json()["insights"]} >= {
        "abnormal_return",
        "rolling_beta_change",
        "opening_gap",
    }


def test_api_response_schemas_and_cache_metadata(
    provider: CachedMarketDataProvider,
) -> None:
    search = api_get(provider, "/api/v1/instruments/search?query=app")
    assert search.status_code == 200
    assert search.json()[0]["symbol"] == "AAPL"

    first = api_get(provider, "/api/v1/quotes/AAPL")
    second = api_get(provider, "/api/v1/quotes/AAPL")
    assert first.json()["status"]["data_kind"] == "simulated"
    assert second.json()["status"]["data_kind"] == "cached"
    assert second.json()["status"]["cache_created_at"] is not None
    assert second.json()["status"]["stale"] is False

    schema = api_get(provider, "/openapi.json").json()
    assert "AnalyticsSnapshot" in schema["components"]["schemas"]
    assert "QuantitativeInsight" in schema["components"]["schemas"]
    assert "ProvenanceContract" in schema["components"]["schemas"]
    assert "MarketEvent" in schema["components"]["schemas"]


def test_data_source_contract_is_public_and_machine_readable(
    provider: CachedMarketDataProvider,
) -> None:
    response = api_get(provider, "/api/v1/data-sources")

    assert response.status_code == 200
    payload = response.json()
    assert payload["contract_version"] == "1.1.0"
    assert payload["credential_policy"] == "server_only"
    assert {source["source_id"] for source in payload["sources"]} == {
        "marketlens_mock",
        "tiingo",
        "alpaca",
        "alpha_vantage",
        "federal_reserve",
        "sec_edgar",
    }
    assert all("capabilities" in source for source in payload["sources"])


def test_missing_and_invalid_symbols_have_stable_errors(
    provider: CachedMarketDataProvider,
) -> None:
    missing = api_get(provider, "/api/v1/quotes/UNKNOWN")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "instrument_not_found"

    invalid = api_get(provider, "/api/v1/quotes/AAPL%2F..")
    assert invalid.status_code in {404, 422}


def test_unavailable_news_is_an_explicit_empty_state(
    provider: CachedMarketDataProvider,
) -> None:
    response = api_get(provider, "/api/v1/news?symbol=AAPL")
    assert response.status_code == 200
    assert response.json() == {
        "articles": [],
        "available": False,
        "message": "No verified market news is available for this selection.",
    }


def test_unified_events_api_filters_and_exposes_cache_and_source_state(
    provider: CachedMarketDataProvider,
) -> None:
    response = api_get(
        provider,
        "/api/v1/events?symbol=aapl&types=news,corporate_action&limit=10",
    )

    assert response.status_code == 200
    payload = response.json()
    assert [event["event_type"] for event in payload["events"]] == [
        "news",
        "corporate_action",
    ]
    assert all(event["related_symbols"] == ["AAPL"] for event in payload["events"])
    assert all(event["provenance"]["quality"] == "simulated" for event in payload["events"])
    assert payload["sources"] == [
        {
            "source_id": "marketlens_mock",
            "source_name": "MarketLens Synthetic",
            "state": "available",
            "event_count": 2,
            "rate_limit_policy": "none",
        }
    ]
    assert payload["partial"] is False
    assert payload["cache"]["hit"] is False
    assert payload["cache"]["ttl_seconds"] == 300


@pytest.mark.parametrize(
    "query",
    [
        "symbol=AAPL&types=rumor",
        "symbol=AAPL&from=2026-07-27T12:00:00",
        "symbol=AAPL&from=2026-07-28T12:00:00Z&to=2026-07-27T12:00:00Z",
        "symbol=AAPL&limit=101",
        "symbol=AAPL%2FBAD",
    ],
)
def test_unified_events_api_validates_filters(
    provider: CachedMarketDataProvider, query: str
) -> None:
    response = api_get(provider, f"/api/v1/events?{query}")

    assert response.status_code == 422


def test_unified_events_api_has_an_explicit_empty_range(
    provider: CachedMarketDataProvider,
) -> None:
    response = api_get(provider, "/api/v1/events?symbol=AAPL&from=2030-01-01T00:00:00Z")

    assert response.status_code == 200
    assert response.json()["events"] == []
    assert response.json()["sources"][0]["state"] == "available"


def test_market_overview_marks_unsupported_data(
    provider: CachedMarketDataProvider,
) -> None:
    response = api_get(provider, "/api/v1/market/overview")
    assert response.status_code == 200
    assert response.json()["breadth"]["supported"] is False
    assert response.json()["breadth"]["reason"]


def test_provider_failure_is_sanitized() -> None:
    class FailingProvider(MockMarketDataProvider):
        async def get_quote(self, symbol: str) -> Quote:
            raise ProviderUnavailableError("Controlled provider outage")

    response = api_get(FailingProvider(), "/api/v1/quotes/AAPL")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "provider_unavailable"
    assert "http" not in response.text.lower()


def test_provider_entitlement_failure_has_a_stable_error() -> None:
    class UnentitledProvider(MockMarketDataProvider):
        async def get_quote(self, symbol: str) -> Quote:
            raise ProviderEntitlementError("Provider plan does not include this feed")

    response = api_get(UnentitledProvider(), "/api/v1/quotes/AAPL")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "provider_entitlement_required"


def test_untrusted_request_ids_are_replaced(provider: CachedMarketDataProvider) -> None:
    async def override_provider() -> MarketDataProvider:
        return provider

    app.dependency_overrides[get_provider] = override_provider

    async def request() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get(
                "/api/v1/health", headers={"X-Request-ID": "not allowed whitespace"}
            )

    try:
        response = asyncio.run(request())
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "not allowed whitespace"
