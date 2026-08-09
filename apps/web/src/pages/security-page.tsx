import { useQuery } from "@tanstack/react-query"

import {
  analyticsQuery,
  eventsQuery,
  historyQuery,
  insightsQuery,
  profileQuery,
  quoteQuery,
} from "@/api/queries"
import {
  BenchmarkSelector,
  benchmarkFromSearch,
  type BenchmarkSymbol,
} from "@/components/benchmark-selector"
import { ErrorPanel } from "@/components/error-panel"
import { MarketEventStream } from "@/components/market-event-stream"
import { LoadingSkeleton } from "@/components/loading-skeleton"
import { QuoteHeader } from "@/components/quote-header"
import { AnalyticsPanel } from "@/features/security/analytics-panel"
import { InsightsPanel } from "@/features/security/insights-panel"
import { SecurityChartPanel } from "@/features/security/security-chart-panel"
import { useRouter } from "@/hooks/use-router"
import { useWatchlistContext } from "@/hooks/use-watchlist-context"

interface SecurityPageProps {
  symbol: string
}

export function SecurityPage({ symbol }: SecurityPageProps) {
  const { navigate, search } = useRouter()
  const watchlist = useWatchlistContext()
  const benchmark = benchmarkFromSearch(search)
  const quote = useQuery(quoteQuery(symbol))
  const profile = useQuery(profileQuery(symbol))
  const history = useQuery(historyQuery(symbol))
  const analytics = useQuery(analyticsQuery(symbol, benchmark))
  const insights = useQuery(insightsQuery(symbol, benchmark))
  const events = useQuery(eventsQuery(symbol))
  const watched = watchlist.symbols.includes(symbol)
  const changeBenchmark = (nextBenchmark: BenchmarkSymbol) => {
    const parameters = new URLSearchParams(search)
    if (nextBenchmark === "SPY") parameters.delete("benchmark")
    else parameters.set("benchmark", nextBenchmark)
    const query = parameters.toString()
    navigate(`/security/${symbol}${query ? `?${query}` : ""}`)
  }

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
          watched={watched}
          onToggleWatch={() => (watched ? watchlist.remove(symbol) : watchlist.add(symbol))}
        />
      ) : null}

      <div className="grid min-w-0 gap-3 p-3 xl:grid-cols-[minmax(0,1fr)_360px] xl:p-4">
        <BenchmarkSelector
          value={benchmark}
          onChange={changeBenchmark}
          isRefreshing={analytics.isFetching || insights.isFetching}
          observationCount={
            analytics.data?.benchmark === benchmark ? analytics.data.observation_count : undefined
          }
        />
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

          {events.isLoading ? (
            <LoadingSkeleton rows={4} height="h-72" />
          ) : events.isError ? (
            <ErrorPanel
              title="Market events unavailable"
              error={events.error}
              onRetry={() => void events.refetch()}
            />
          ) : events.data ? (
            <MarketEventStream response={events.data} symbol={symbol} />
          ) : null}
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
