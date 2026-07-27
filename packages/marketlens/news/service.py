import asyncio

import structlog

from marketlens.data.cache import MemoryTTLCache
from marketlens.data.models import NewsArticle
from marketlens.data.providers.base import MarketDataProvider
from marketlens.news.sources import NewsSource

logger = structlog.get_logger(__name__)


class NewsService:
    """Provider-neutral boundary for normalized article retrieval."""

    def __init__(
        self, sources: list[NewsSource] | None = None, *, cache_ttl_seconds: float = 300
    ) -> None:
        self._sources = sources or []
        self._primary_source_names = tuple(dict.fromkeys(source.name for source in self._sources))
        self._cache = MemoryTTLCache[list[NewsArticle]](cache_ttl_seconds)

    def _select(self, articles: list[NewsArticle], limit: int) -> list[NewsArticle]:
        selected = list(articles[:limit])
        selected_sources = {article.source for article in selected}
        for source_name in self._primary_source_names:
            if source_name in selected_sources:
                continue
            primary = next((article for article in articles if article.source == source_name), None)
            if primary is None:
                continue
            replace_index = next(
                (
                    index
                    for index in range(len(selected) - 1, -1, -1)
                    if selected[index].source not in self._primary_source_names
                ),
                None,
            )
            if replace_index is None:
                continue
            selected[replace_index] = primary
            selected_sources.add(source_name)
        return sorted(selected, key=lambda article: article.published_at, reverse=True)

    async def latest(
        self,
        provider: MarketDataProvider,
        symbol: str | None = None,
        limit: int = 20,
    ) -> list[NewsArticle]:
        if not 1 <= limit <= 50:
            raise ValueError("News limit must be between 1 and 50")
        cache_key = symbol.upper() if symbol else "__market__"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return self._select(cached.value, limit)

        fetch_limit = 50
        source_names = [provider.name, *(source.name for source in self._sources)]
        results = await asyncio.gather(
            provider.get_news(symbol=symbol, limit=fetch_limit),
            *(source.latest(symbol, fetch_limit) for source in self._sources),
            return_exceptions=True,
        )
        articles: list[NewsArticle] = []
        had_success = False
        for source_name, result in zip(source_names, results, strict=True):
            if isinstance(result, BaseException):
                if isinstance(result, asyncio.CancelledError):
                    raise result
                if isinstance(result, Exception):
                    logger.warning("news_source_unavailable", source=source_name)
                    continue
                raise result
            had_success = True
            articles.extend(result)

        unique: list[NewsArticle] = []
        urls: set[str] = set()
        headlines: set[tuple[str, str]] = set()
        for article in sorted(articles, key=lambda item: item.published_at, reverse=True):
            url_key = str(article.url).rstrip("/").lower()
            headline_key = (article.source.casefold(), " ".join(article.title.casefold().split()))
            if url_key in urls or headline_key in headlines:
                continue
            urls.add(url_key)
            headlines.add(headline_key)
            unique.append(article)
        if had_success:
            self._cache.set(cache_key, unique)
        return self._select(unique, limit)

    async def close(self) -> None:
        await asyncio.gather(*(source.close() for source in self._sources), return_exceptions=True)
