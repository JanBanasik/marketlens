import { ExternalLink } from "lucide-react"

import { EmptyState } from "@/components/empty-state"
import type { NewsResponse } from "@/types/market"
import { formatDateTime } from "@/utils/format"

interface NewsFeedProps {
  news: NewsResponse
}

export function NewsFeed({ news }: NewsFeedProps) {
  if (!news.available || news.articles.length === 0) {
    return (
      <EmptyState
        title="No verified news available"
        description={news.message ?? "The active provider did not return news for this selection."}
      />
    )
  }
  return (
    <div className="divide-y">
      {news.articles.map((article) => (
        <article key={article.id} className="px-4 py-3">
          <div className="flex items-start gap-2">
            <a
              href={article.url}
              target="_blank"
              rel="noreferrer"
              className="flex-1 text-xs leading-relaxed font-medium hover:text-primary"
            >
              {article.title}
            </a>
            <ExternalLink className="mt-0.5 size-3 shrink-0 text-muted-foreground" aria-hidden="true" />
          </div>
          <p className="mt-1 font-mono text-[9px] text-muted-foreground">
            {article.source} · {formatDateTime(article.published_at)}
          </p>
          {article.summary ? (
            <p className="mt-2 line-clamp-3 text-[10px] leading-relaxed text-muted-foreground">
              {article.summary}
            </p>
          ) : null}
        </article>
      ))}
    </div>
  )
}
