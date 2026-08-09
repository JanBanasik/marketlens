import type { ReactNode } from "react"

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import type { AnalyticsSnapshot } from "@/types/market"
import { cn } from "@/utils/cn"
import { formatPercent } from "@/utils/format"

type ValueTone = "positive" | "negative" | "warning" | "neutral"

interface ContextRowProps {
  label: string
  value: string
  detail?: string
  tone?: ValueTone
}

function ContextRow({ label, value, detail, tone = "neutral" }: ContextRowProps) {
  return (
    <div className="flex items-baseline justify-between gap-3 border-b border-border/70 py-1.5 last:border-0">
      <dt className="min-w-0 text-[10px] text-muted-foreground">
        {label}
        {detail ? <span className="ml-1 text-[9px] text-muted-foreground/70">{detail}</span> : null}
      </dt>
      <dd
        className={cn("metric-number shrink-0 text-[11px] font-semibold", {
          "text-emerald-400": tone === "positive",
          "text-red-400": tone === "negative",
          "text-amber-400": tone === "warning",
        })}
      >
        {value}
      </dd>
    </div>
  )
}

interface ContextGroupProps {
  title: string
  children: ReactNode
}

function ContextGroup({ title, children }: ContextGroupProps) {
  return (
    <div className="min-w-0">
      <h3 className="mb-1 font-mono text-[9px] font-semibold tracking-[0.14em] text-muted-foreground uppercase">
        {title}
      </h3>
      <dl>{children}</dl>
    </div>
  )
}

const directionalTone = (value: number | null | undefined): ValueTone =>
  value == null ? "neutral" : value > 0 ? "positive" : value < 0 ? "negative" : "neutral"

const decimal = (value: number | null | undefined): string =>
  value == null ? "—" : value.toFixed(2)

const unsignedPercent = (value: number | null | undefined, digits = 1): string =>
  value == null ? "—" : `${value.toFixed(digits)}%`

const delta = (current: number | null | undefined, previous: number | null | undefined): string => {
  if (current == null || previous == null) return "—"
  const change = current - previous
  return `${change >= 0 ? "+" : ""}${change.toFixed(2)}`
}

interface StatisticalContextProps {
  analytics: AnalyticsSnapshot
}

export function StatisticalContext({ analytics }: StatisticalContextProps) {
  const momentum = analytics.momentum_returns
  const movingAverages = analytics.moving_average_distance
  const comparableFrequency =
    analytics.comparable_move_frequency == null
      ? null
      : analytics.comparable_move_frequency * 100

  return (
    <Card>
      <CardHeader className="flex-wrap">
        <div>
          <CardTitle>Statistical context</CardTitle>
          <p className="mt-1 text-[9px] text-muted-foreground">
            Deterministic measures from {analytics.observation_count.toLocaleString()} aligned daily observations
          </p>
        </div>
        <span className="rounded border border-border bg-secondary/50 px-2 py-1 font-mono text-[9px] text-muted-foreground">
          Benchmark {analytics.benchmark}
        </span>
      </CardHeader>
      <CardContent className="grid gap-x-6 gap-y-4 p-3 sm:grid-cols-2 2xl:grid-cols-4">
        <ContextGroup title="Momentum returns">
          {[5, 20, 60, 252].map((period) => {
            const value = momentum[String(period)]
            return (
              <ContextRow
                key={period}
                label={period === 252 ? "1 year" : `${period} sessions`}
                value={formatPercent(value == null ? null : value * 100)}
                tone={directionalTone(value)}
              />
            )
          })}
        </ContextGroup>

        <ContextGroup title="Trend position">
          {[20, 50, 200].map((window) => {
            const value = movingAverages[String(window)]
            return (
              <ContextRow
                key={window}
                label={`Price vs MA${window}`}
                value={formatPercent(value == null ? null : value * 100)}
                tone={directionalTone(value)}
              />
            )
          })}
          <ContextRow
            label="Distance from 52W high"
            value={formatPercent(
              analytics.distance_from_52_week_high == null
                ? null
                : analytics.distance_from_52_week_high * 100,
            )}
            tone={
              (analytics.distance_from_52_week_high ?? 0) <= -0.2 ? "warning" : "neutral"
            }
          />
        </ContextGroup>

        <ContextGroup title="Risk history">
          <ContextRow
            label="Maximum drawdown"
            value={formatPercent(analytics.maximum_drawdown * 100)}
            tone={analytics.maximum_drawdown < 0 ? "negative" : "neutral"}
          />
          <ContextRow
            label="Longest drawdown"
            value={`${analytics.maximum_drawdown_duration.toLocaleString()} sessions`}
          />
          <ContextRow
            label="Volatility percentile"
            value={
              analytics.volatility_percentile == null
                ? "—"
                : `${analytics.volatility_percentile.toFixed(1)}th`
            }
            tone={(analytics.volatility_percentile ?? 0) >= 90 ? "warning" : "neutral"}
          />
          <ContextRow
            label="Comparable |return|"
            detail="empirical"
            value={unsignedPercent(comparableFrequency)}
            tone={comparableFrequency != null && comparableFrequency <= 5 ? "warning" : "neutral"}
          />
        </ContextGroup>

        <ContextGroup title={`Relative to ${analytics.benchmark}`}>
          <ContextRow
            label="Aligned-period return"
            value={formatPercent(
              analytics.benchmark_relative_return == null
                ? null
                : analytics.benchmark_relative_return * 100,
            )}
            tone={directionalTone(analytics.benchmark_relative_return)}
          />
          <ContextRow label="Rolling beta" value={decimal(analytics.rolling_beta)} />
          <ContextRow
            label="Beta change"
            detail="vs 20 sessions ago"
            value={delta(analytics.rolling_beta, analytics.previous_beta)}
          />
          <ContextRow
            label="Correlation change"
            detail="vs 20 sessions ago"
            value={delta(analytics.rolling_correlation, analytics.previous_correlation)}
          />
        </ContextGroup>
      </CardContent>
    </Card>
  )
}
