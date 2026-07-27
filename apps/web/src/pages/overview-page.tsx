import { useQuery } from "@tanstack/react-query"
import { Gauge, ShieldAlert } from "lucide-react"

import { overviewQuery } from "@/api/queries"
import { ErrorPanel } from "@/components/error-panel"
import { LoadingSkeleton } from "@/components/loading-skeleton"
import { MarketSectionCard } from "@/components/market-section-card"
import { MoversTable } from "@/components/movers-table"
import { NewsFeed } from "@/components/news-feed"
import { ProviderStatus } from "@/components/provider-status"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { cn } from "@/utils/cn"

export function OverviewPage() {
  const overview = useQuery(overviewQuery)
  if (overview.isLoading) {
    return <div className="grid gap-3 p-4 md:grid-cols-2"><LoadingSkeleton /><LoadingSkeleton /><LoadingSkeleton /><LoadingSkeleton /></div>
  }
  if (overview.isError) {
    return <div className="p-4"><ErrorPanel title="Market overview unavailable" error={overview.error} onRetry={() => void overview.refetch()} /></div>
  }
  if (!overview.data) return null
  const data = overview.data
  const riskAvailable = data.risk_regime !== "unavailable"
  return (
    <div className="p-3 xl:p-5">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] tracking-[0.16em] text-primary uppercase">Global monitor</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight">Market overview</h1>
          <p className="mt-1 text-xs text-muted-foreground">Cross-asset context with explicit provider coverage.</p>
        </div>
        <ProviderStatus status={data.status} />
      </div>

      <div className="mb-3 grid gap-3 md:grid-cols-2">
        <Card>
          <CardContent className="flex items-center gap-4 p-4">
            <span className="rounded-md bg-amber-950/60 p-2 text-amber-400"><Gauge className="size-5" /></span>
            <div className="flex-1">
              <p className="text-[10px] tracking-widest text-muted-foreground uppercase">Risk regime</p>
              <p className="mt-1 text-sm font-semibold capitalize">{data.risk_regime}</p>
            </div>
            <span
              className={cn(
                "metric-number text-2xl font-semibold",
                riskAvailable ? "text-amber-400" : "text-muted-foreground",
              )}
            >
              {riskAvailable ? data.risk_score.toFixed(0) : "—"}
            </span>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center gap-4 p-4">
            <span className="rounded-md bg-sky-950/60 p-2 text-sky-400"><ShieldAlert className="size-5" /></span>
            <div>
              <p className="text-[10px] tracking-widest text-muted-foreground uppercase">Data integrity</p>
              <p className="mt-1 text-xs leading-relaxed">Unsupported breadth and direct-yield fields remain visibly unavailable. Synthetic observations are never labeled live.</p>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-3 md:grid-cols-2 2xl:grid-cols-4">
        <MarketSectionCard section={data.indices} />
        <MarketSectionCard section={data.fx} />
        <MarketSectionCard section={data.commodities} />
        <MarketSectionCard section={data.yields} />
      </div>
      <div className="mt-3 grid gap-3 xl:grid-cols-[1fr_1fr_1.4fr]">
        <MoversTable title="Top movers" movers={data.gainers} />
        <MoversTable title="Bottom movers" movers={data.losers} />
        <MarketSectionCard section={data.breadth} />
      </div>
      <Card className="mt-3">
        <CardHeader><CardTitle>Latest market news</CardTitle></CardHeader>
        <NewsFeed news={{ articles: data.news, available: data.news.length > 0, message: "No verified provider or primary-source market news is available." }} />
      </Card>
    </div>
  )
}
