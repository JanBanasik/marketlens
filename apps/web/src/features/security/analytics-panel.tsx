import { DrawdownChart } from "@/components/drawdown-chart"
import { MetricCard } from "@/components/metric-card"
import { PerformanceChart } from "@/components/performance-chart"
import { StatisticalContext } from "@/components/statistical-context"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { VolatilityChart } from "@/components/volatility-chart"
import type { AnalyticsSnapshot } from "@/types/market"
import { formatPercent } from "@/utils/format"

interface AnalyticsPanelProps {
  analytics: AnalyticsSnapshot
}

export function AnalyticsPanel({ analytics }: AnalyticsPanelProps) {
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-2 md:grid-cols-3 xl:grid-cols-6">
        <MetricCard
          label="Daily return"
          value={formatPercent(
            analytics.latest_return == null ? null : analytics.latest_return * 100,
          )}
          detail={
            analytics.latest_return_percentile == null
              ? "Percentile unavailable"
              : `${analytics.latest_return_percentile.toFixed(1)}th percentile`
          }
          tone={
            analytics.latest_return == null
              ? "neutral"
              : analytics.latest_return >= 0
                ? "positive"
                : "negative"
          }
        />
        <MetricCard
          label="Realized vol"
          value={formatPercent(
            analytics.realized_volatility == null ? null : analytics.realized_volatility * 100,
          )}
          detail="20D annualized"
          tone={(analytics.volatility_percentile ?? 0) >= 90 ? "warning" : "neutral"}
        />
        <MetricCard
          label="Drawdown"
          value={formatPercent(analytics.current_drawdown * 100)}
          detail={`${analytics.drawdown_duration} sessions`}
          tone={analytics.current_drawdown < 0 ? "negative" : "neutral"}
        />
        <MetricCard
          label="Volume z"
          value={analytics.volume_zscore?.toFixed(2) ?? "—"}
          detail={`${analytics.volume_percentile?.toFixed(1) ?? "—"}th percentile`}
          tone={Math.abs(analytics.volume_zscore ?? 0) >= 2 ? "warning" : "neutral"}
        />
        <MetricCard
          label="Rolling beta"
          value={analytics.rolling_beta?.toFixed(2) ?? "—"}
          detail={`Prior ${analytics.previous_beta?.toFixed(2) ?? "—"}`}
        />
        <MetricCard
          label="Correlation"
          value={analytics.rolling_correlation?.toFixed(2) ?? "—"}
          detail={`Prior ${analytics.previous_correlation?.toFixed(2) ?? "—"}`}
        />
      </div>
      <StatisticalContext analytics={analytics} />
      <div className="grid gap-3 xl:grid-cols-3">
        <Card>
          <CardHeader><CardTitle>Drawdown path</CardTitle></CardHeader>
          <CardContent className="p-2"><DrawdownChart points={analytics.drawdown_series ?? []} /></CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Realized volatility</CardTitle></CardHeader>
          <CardContent className="p-2"><VolatilityChart points={analytics.volatility_series ?? []} /></CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Vs {analytics.benchmark}</CardTitle></CardHeader>
          <CardContent className="p-2"><PerformanceChart points={analytics.relative_performance_series ?? []} /></CardContent>
        </Card>
      </div>
    </div>
  )
}
