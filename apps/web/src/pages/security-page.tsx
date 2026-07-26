import { useQuery } from "@tanstack/react-query"

import {
  analyticsQuery,
  historyQuery,
  insightsQuery,
  newsQuery,
  profileQuery,
  quoteQuery,
} from "@/api/queries"
import { ErrorPanel } from "@/components/error-panel"
import { LoadingSkeleton } from "@/components/loading-skeleton"
import { NewsFeed } from "@/components/news-feed"
import { QuoteHeader } from "@/components/quote-header"
import { Card, CardHeader, CardTitle } from "@/components/ui/card"
import { AnalyticsPanel } from "@/features/security/analytics-panel"
import { InsightsPanel } from "@/features/security/insights-panel"
import { SecurityChartPanel } from "@/features/security/security-chart-panel"
import { useWatchlistContext } from "@/hooks/use-watchlist-context"

interface SecurityPageProps {
  symbol: string
}

export function SecurityPage({ symbol }: SecurityPageProps) {
  const watchlist = useWatchlistContext()
  const quote = useQuery(quoteQuery(symbol))
  const profile = useQuery(profileQuery(symbol))
  const history = useQuery(historyQuery(symbol))
  const analytics = useQuery(analyticsQuery(symbol))
  const insights = useQuery(insightsQuery(symbol))
  const news = useQuery(newsQuery(symbol))

  return (
    <div>
      {quote.isLoading ? (
        <div className="p-4"><LoadingSkeleton rows={2} height="h-20" /></div>
      ) : quote.isError ? (
        <div className="p-4"><ErrorPanel title="Quote unavailable" error={quote.error} onRetry={() => void quote.refetch()} /></div>
      ) : quote.data ? (
        <QuoteHeader
          quote={quote.data}
          profile={profile.data}
          watched={watchlist.symbols.includes(symbol)}
          onAdd={() => watchlist.add(symbol)}
        />
      ) : null}

      <div className="grid min-w-0 gap-3 p-3 xl:grid-cols-[minmax(0,1fr)_360px] xl:p-4">
        <div className="min-w-0 space-y-3">
          {history.isLoading ? (
            <LoadingSkeleton rows={6} height="h-[520px]" />
          ) : history.isError ? (
            <ErrorPanel title="Price history unavailable" error={history.error} onRetry={() => void history.refetch()} />
          ) : history.data ? (
            <SecurityChartPanel history={history.data} />
          ) : null}

          {analytics.isLoading ? (
            <LoadingSkeleton rows={4} />
          ) : analytics.isError ? (
            <ErrorPanel title="Analytics unavailable" error={analytics.error} onRetry={() => void analytics.refetch()} />
          ) : analytics.data ? (
            <AnalyticsPanel analytics={analytics.data} />
          ) : null}

          <Card>
            <CardHeader><CardTitle>Relevant market news</CardTitle></CardHeader>
            {news.isLoading ? (
              <div className="p-4"><LoadingSkeleton rows={3} height="h-28" /></div>
            ) : news.isError ? (
              <div className="p-4"><ErrorPanel error={news.error} onRetry={() => void news.refetch()} /></div>
            ) : news.data ? (
              <NewsFeed news={news.data} />
            ) : null}
          </Card>
        </div>

        <aside className="min-w-0 xl:max-h-[calc(100vh-5rem)] xl:overflow-y-auto xl:pr-1">
          {insights.isLoading ? (
            <LoadingSkeleton rows={8} height="h-[600px]" />
          ) : insights.isError ? (
            <ErrorPanel title="Insights unavailable" error={insights.error} onRetry={() => void insights.refetch()} />
          ) : insights.data ? (
            <InsightsPanel response={insights.data} />
          ) : null}
        </aside>
      </div>
    </div>
  )
}
