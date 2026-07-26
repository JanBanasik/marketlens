from marketlens.data.models import NewsArticle
from marketlens.data.providers.base import MarketDataProvider


class NewsService:
    """Provider-neutral boundary for normalized article retrieval."""

    async def latest(
        self,
        provider: MarketDataProvider,
        symbol: str | None = None,
        limit: int = 20,
    ) -> list[NewsArticle]:
        if not 1 <= limit <= 50:
            raise ValueError("News limit must be between 1 and 50")
        articles = await provider.get_news(symbol=symbol, limit=limit)
        return sorted(articles, key=lambda article: article.published_at, reverse=True)[:limit]
