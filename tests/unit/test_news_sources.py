from datetime import UTC, datetime, timedelta

import httpx
import pytest
from marketlens.common.errors import ProviderUnavailableError
from marketlens.data.models import NewsArticle
from marketlens.data.providers.mock import MockMarketDataProvider
from marketlens.news.service import NewsService
from marketlens.news.sources import FederalReserveNewsSource, SecEdgarNewsSource


@pytest.mark.asyncio
async def test_federal_reserve_feed_is_normalized_and_cached() -> None:
    requests = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requests
        requests += 1
        assert str(request.url) == FederalReserveNewsSource.feed_url
        return httpx.Response(
            200,
            content=b"""<?xml version="1.0"?>
                <rss><channel><item>
                  <title>Federal Reserve issues FOMC statement</title>
                  <link>https://www.federalreserve.gov/newsevents/pressreleases/test.htm</link>
                  <guid>fed-test-guid</guid>
                  <description><![CDATA[<p>Policy &amp; implementation details.</p>]]></description>
                  <pubDate>Wed, 29 Jul 2026 18:00:00 GMT</pubDate>
                </item></channel></rss>""",
            request=request,
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        source = FederalReserveNewsSource(client=client)
        first = await source.latest("AAPL", 10)
        second = await source.latest(None, 10)

    assert requests == 1
    assert first == second
    assert first[0].source == "Federal Reserve"
    assert first[0].published_at == datetime(2026, 7, 29, 18, tzinfo=UTC)
    assert first[0].summary == "Policy & implementation details."
    assert first[0].related_symbols == []


@pytest.mark.asyncio
async def test_sec_ticker_and_material_filings_are_normalized_and_cached() -> None:
    requested_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_paths.append(request.url.path)
        assert request.headers["User-Agent"] == "MarketLens test@example.com"
        if request.url.path == "/files/company_tickers_exchange.json":
            return httpx.Response(
                200,
                json={
                    "fields": ["cik", "name", "ticker", "exchange"],
                    "data": [[320193, "Apple Inc.", "AAPL", "Nasdaq"]],
                },
                request=request,
            )
        assert request.url.path == "/submissions/CIK0000320193.json"
        return httpx.Response(
            200,
            json={
                "filings": {
                    "recent": {
                        "accessionNumber": ["0000320193-26-000001", "0000320193-26-000002"],
                        "acceptanceDateTime": ["2026-07-25T16:10:30Z", "2026-07-24T10:00:00Z"],
                        "filingDate": ["2026-07-25", "2026-07-24"],
                        "reportDate": ["2026-06-30", "2026-07-24"],
                        "form": ["10-Q", "4"],
                        "items": ["", ""],
                        "primaryDocument": ["aapl-20260630.htm", "ownership.xml"],
                        "primaryDocDescription": ["Quarterly report", "Ownership filing"],
                    }
                }
            },
            request=request,
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        source = SecEdgarNewsSource("MarketLens test@example.com", client=client)
        first = await source.latest("aapl", 20)
        second = await source.latest("AAPL", 20)

    assert requested_paths == [
        "/files/company_tickers_exchange.json",
        "/submissions/CIK0000320193.json",
    ]
    assert first == second
    assert len(first) == 1
    assert first[0].id == "sec-0000320193-26-000001"
    assert first[0].title == "10-Q filing — Apple Inc."
    assert first[0].related_symbols == ["AAPL"]
    assert str(first[0].url).endswith(
        "/Archives/edgar/data/320193/000032019326000001/aapl-20260630.htm"
    )


@pytest.mark.asyncio
async def test_news_service_deduplicates_and_isolates_source_failures() -> None:
    published_at = datetime(2026, 7, 27, 12, tzinfo=UTC)
    article = NewsArticle(
        id="provider-1",
        source_id="test_wire",
        title="A material update",
        source="Wire",
        published_at=published_at,
        url="https://example.com/story",
    )

    class Provider(MockMarketDataProvider):
        async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
            return [article]

    class DuplicateSource:
        name = "Wire"

        async def latest(self, symbol: str | None, limit: int) -> list[NewsArticle]:
            return [article.model_copy(update={"id": "duplicate"})]

        async def close(self) -> None:
            return None

    class FailingSource:
        name = "Unavailable primary source"

        async def latest(self, symbol: str | None, limit: int) -> list[NewsArticle]:
            raise ProviderUnavailableError("internal upstream detail")

        async def close(self) -> None:
            return None

    service = NewsService([DuplicateSource(), FailingSource()])
    result = await service.latest(Provider(), "AAPL", 20)

    assert result == [article]


def test_sec_source_requires_an_explicit_user_agent() -> None:
    with pytest.raises(ValueError, match="SEC User-Agent"):
        SecEdgarNewsSource("  ")


@pytest.mark.asyncio
async def test_news_service_keeps_primary_sources_visible_under_a_busy_wire_feed() -> None:
    now = datetime(2026, 7, 27, 18, tzinfo=UTC)

    class BusyProvider(MockMarketDataProvider):
        async def get_news(self, symbol: str | None = None, limit: int = 20) -> list[NewsArticle]:
            return [
                NewsArticle(
                    id=f"wire-{index}",
                    source_id="test_wire",
                    title=f"Wire update {index}",
                    source="Wire",
                    published_at=now - timedelta(minutes=index),
                    url=f"https://example.com/wire/{index}",
                )
                for index in range(20)
            ]

    class PrimarySource:
        name = "Official source"

        async def latest(self, symbol: str | None, limit: int) -> list[NewsArticle]:
            return [
                NewsArticle(
                    id="official-1",
                    source_id="test_official",
                    title="Official release",
                    source=self.name,
                    published_at=now - timedelta(days=1),
                    url="https://example.gov/release",
                )
            ]

        async def close(self) -> None:
            return None

    result = await NewsService([PrimarySource()]).latest(BusyProvider(), limit=3)

    assert len(result) == 3
    assert [article.source for article in result].count("Official source") == 1
    assert result[-1].title == "Official release"
