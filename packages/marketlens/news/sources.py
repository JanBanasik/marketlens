from __future__ import annotations

import asyncio
import html
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
from typing import ClassVar, Protocol, runtime_checkable
from xml.etree import ElementTree

import httpx
import structlog

from marketlens.common.errors import ProviderRateLimitError, ProviderUnavailableError
from marketlens.data.cache import MemoryTTLCache
from marketlens.data.models import NewsArticle

logger = structlog.get_logger(__name__)
_HTML_TAG = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"\s+")


@runtime_checkable
class NewsSource(Protocol):
    name: str

    async def latest(self, symbol: str | None, limit: int) -> list[NewsArticle]: ...

    async def close(self) -> None: ...


def _plain_text(value: str | None) -> str | None:
    if not value:
        return None
    text = html.unescape(_HTML_TAG.sub(" ", value))
    normalized = _WHITESPACE.sub(" ", text).strip()
    return normalized or None


def _stable_id(prefix: str, value: str) -> str:
    return f"{prefix}-{sha256(value.encode()).hexdigest()[:20]}"


class FederalReserveNewsSource:
    """Official Federal Reserve press-release feed, normalized as market news."""

    name = "Federal Reserve"
    feed_url = "https://www.federalreserve.gov/feeds/press_all.xml"

    def __init__(
        self,
        *,
        cache_ttl_seconds: float = 300,
        timeout_seconds: float = 12,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._cache = MemoryTTLCache[list[NewsArticle]](cache_ttl_seconds)
        self._fetch_lock = asyncio.Lock()
        self._owns_client = client is None
        self._headers = {
            "Accept": "application/rss+xml, application/xml;q=0.9",
            "User-Agent": "MarketLens/0.1 (+https://github.com/JanBanasik/marketlens)",
        }
        self._client = client or httpx.AsyncClient(
            timeout=timeout_seconds,
            headers=self._headers,
        )

    @staticmethod
    def _published_at(value: str | None) -> datetime:
        if not value:
            raise ValueError("missing publication date")
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    @classmethod
    def _parse(cls, content: bytes) -> list[NewsArticle]:
        try:
            root = ElementTree.fromstring(content)
        except ElementTree.ParseError as error:
            raise ProviderUnavailableError("Federal Reserve feed was malformed") from error

        articles: list[NewsArticle] = []
        for item in root.findall("./channel/item"):
            title = _plain_text(item.findtext("title"))
            url = (item.findtext("link") or "").strip()
            if not title or not url:
                continue
            try:
                published_at = cls._published_at(item.findtext("pubDate"))
                articles.append(
                    NewsArticle(
                        id=_stable_id("fed", item.findtext("guid") or url),
                        source_id="federal_reserve",
                        title=title,
                        source=cls.name,
                        published_at=published_at,
                        url=url,
                        summary=_plain_text(item.findtext("description")),
                    )
                )
            except (TypeError, ValueError):
                continue
        return sorted(articles, key=lambda article: article.published_at, reverse=True)

    async def latest(self, symbol: str | None, limit: int) -> list[NewsArticle]:
        result_limit = min(limit, 5) if symbol else limit
        cached = self._cache.get("press_all")
        if cached is not None:
            return cached.value[:result_limit]
        async with self._fetch_lock:
            cached = self._cache.get("press_all")
            if cached is not None:
                return cached.value[:result_limit]
            try:
                response = await self._client.get(self.feed_url, headers=self._headers)
            except httpx.HTTPError as error:
                logger.warning("news_source_request_failed", source=self.name)
                raise ProviderUnavailableError("Federal Reserve feed request failed") from error
            if response.status_code == 429:
                raise ProviderRateLimitError("Federal Reserve feed rate limit reached")
            try:
                response.raise_for_status()
            except httpx.HTTPError as error:
                raise ProviderUnavailableError("Federal Reserve feed was unavailable") from error
            if len(response.content) > 2_000_000:
                raise ProviderUnavailableError("Federal Reserve feed exceeded the size limit")
            articles = self._parse(response.content)
            self._cache.set("press_all", articles)
            return articles[:result_limit]

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()


@dataclass(frozen=True)
class _SecCompany:
    cik: int
    name: str


class SecEdgarNewsSource:
    """Official SEC submissions API, exposed as symbol-specific filing events."""

    name = "SEC EDGAR"
    tickers_url = "https://www.sec.gov/files/company_tickers_exchange.json"
    submissions_base_url = "https://data.sec.gov/submissions"
    material_forms: ClassVar[frozenset[str]] = frozenset(
        {"8-K", "10-Q", "10-K", "6-K", "20-F", "40-F", "DEF 14A", "S-1", "S-3"}
    )

    def __init__(
        self,
        user_agent: str,
        *,
        cache_ttl_seconds: float = 300,
        ticker_cache_ttl_seconds: float = 86_400,
        timeout_seconds: float = 12,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        if not user_agent.strip() or not re.search(r"(?:@|https?://)", user_agent):
            raise ValueError("SEC User-Agent must identify the application and a contact address")
        self._ticker_cache = MemoryTTLCache[dict[str, _SecCompany]](ticker_cache_ttl_seconds)
        self._filing_cache = MemoryTTLCache[list[NewsArticle]](cache_ttl_seconds)
        self._request_lock = asyncio.Lock()
        self._last_request_at = 0.0
        self._owns_client = client is None
        self._headers = {"Accept": "application/json", "User-Agent": user_agent.strip()}
        self._client = client or httpx.AsyncClient(
            timeout=timeout_seconds,
            headers=self._headers,
        )

    async def _json(self, url: str) -> object:
        async with self._request_lock:
            loop = asyncio.get_running_loop()
            delay = 0.125 - (loop.time() - self._last_request_at)
            if delay > 0:
                await asyncio.sleep(delay)
            try:
                response = await self._client.get(url, headers=self._headers)
            except httpx.HTTPError as error:
                logger.warning("news_source_request_failed", source=self.name)
                raise ProviderUnavailableError("SEC EDGAR request failed") from error
            finally:
                self._last_request_at = loop.time()
            if response.status_code == 429:
                raise ProviderRateLimitError("SEC EDGAR fair-access limit reached")
            try:
                response.raise_for_status()
                if len(response.content) > 10_000_000:
                    raise ProviderUnavailableError("SEC EDGAR response exceeded the size limit")
                return response.json()
            except ProviderUnavailableError:
                raise
            except (httpx.HTTPError, ValueError) as error:
                raise ProviderUnavailableError("SEC EDGAR returned an invalid response") from error

    @staticmethod
    def _ticker_map(payload: object) -> dict[str, _SecCompany]:
        if not isinstance(payload, dict):
            raise ProviderUnavailableError("SEC ticker file was malformed")
        fields = payload.get("fields")
        rows = payload.get("data")
        if not isinstance(fields, list) or not isinstance(rows, list):
            raise ProviderUnavailableError("SEC ticker file was malformed")
        try:
            cik_index = fields.index("cik")
            name_index = fields.index("name")
            ticker_index = fields.index("ticker")
            return {
                str(row[ticker_index]).upper(): _SecCompany(
                    cik=int(row[cik_index]), name=str(row[name_index])
                )
                for row in rows
                if isinstance(row, list)
                and len(row) > max(cik_index, name_index, ticker_index)
                and row[ticker_index]
            }
        except (TypeError, ValueError) as error:
            raise ProviderUnavailableError("SEC ticker file was malformed") from error

    async def _companies(self) -> dict[str, _SecCompany]:
        cached = self._ticker_cache.get("companies")
        if cached is not None:
            return cached.value
        companies = self._ticker_map(await self._json(self.tickers_url))
        self._ticker_cache.set("companies", companies)
        return companies

    @staticmethod
    def _accepted_at(value: object, fallback: object) -> datetime:
        raw = str(value or fallback or "").strip()
        if not raw:
            raise ValueError("missing filing date")
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            parsed = datetime.strptime(raw, "%Y%m%d%H%M%S").replace(tzinfo=UTC)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)

    @staticmethod
    def _at(values: Mapping[str, object], key: str, index: int) -> object:
        sequence = values.get(key)
        if not isinstance(sequence, list) or index >= len(sequence):
            return ""
        return sequence[index]

    @classmethod
    def _filings(cls, payload: object, *, symbol: str, company: _SecCompany) -> list[NewsArticle]:
        if not isinstance(payload, dict):
            raise ProviderUnavailableError("SEC submissions response was malformed")
        filings = payload.get("filings")
        recent = filings.get("recent") if isinstance(filings, dict) else None
        if not isinstance(recent, dict):
            raise ProviderUnavailableError("SEC submissions response was malformed")
        accession_numbers = recent.get("accessionNumber")
        if not isinstance(accession_numbers, list):
            raise ProviderUnavailableError("SEC submissions response was malformed")

        articles: list[NewsArticle] = []
        for index, accession_value in enumerate(accession_numbers):
            accession = str(accession_value).strip()
            form = str(cls._at(recent, "form", index)).strip().upper()
            document = str(cls._at(recent, "primaryDocument", index)).strip()
            if not accession or not document or form not in cls.material_forms:
                continue
            try:
                published_at = cls._accepted_at(
                    cls._at(recent, "acceptanceDateTime", index),
                    cls._at(recent, "filingDate", index),
                )
                description = _plain_text(str(cls._at(recent, "primaryDocDescription", index)))
                items = _plain_text(str(cls._at(recent, "items", index)))
                report_date = str(cls._at(recent, "reportDate", index)).strip()
                summary_parts = [part for part in (description, items) if part]
                if report_date:
                    summary_parts.append(f"Reporting period: {report_date}")
                compact_accession = accession.replace("-", "")
                url = (
                    "https://www.sec.gov/Archives/edgar/data/"
                    f"{company.cik}/{compact_accession}/{document}"
                )
                articles.append(
                    NewsArticle(
                        id=f"sec-{accession}",
                        source_id="sec_edgar",
                        title=f"{form} filing — {company.name}",
                        source=cls.name,
                        published_at=published_at,
                        url=url,
                        summary=" · ".join(summary_parts) or None,
                        related_symbols=[symbol],
                    )
                )
            except (TypeError, ValueError):
                continue
        return sorted(articles, key=lambda article: article.published_at, reverse=True)

    async def latest(self, symbol: str | None, limit: int) -> list[NewsArticle]:
        if not symbol:
            return []
        normalized = symbol.upper()
        cached = self._filing_cache.get(normalized)
        if cached is not None:
            return cached.value[:limit]
        company = (await self._companies()).get(normalized)
        if company is None:
            return []
        payload = await self._json(f"{self.submissions_base_url}/CIK{company.cik:010d}.json")
        articles = self._filings(payload, symbol=normalized, company=company)
        self._filing_cache.set(normalized, articles)
        return articles[:limit]

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()
