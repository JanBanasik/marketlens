import { ExternalLink } from "lucide-react"

import { EmptyState } from "@/components/empty-state"
import { Badge } from "@/components/ui/badge"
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
        description={
          news.message ?? "No verified provider or primary-source news is available for this selection."
        }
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
          <div className="mt-1 flex flex-wrap items-center gap-1.5 font-mono text-[9px] text-muted-foreground">
            <span>{article.source} · {formatDateTime(article.published_at)}</span>
            {article.source === "Federal Reserve" || article.source === "SEC EDGAR" ? (
              <Badge variant="info" className="px-1 py-0 text-[8px]">
                Primary source
              </Badge>
            ) : null}
          </div>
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
