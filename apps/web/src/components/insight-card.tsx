import { Activity, ArrowDownRight, ArrowRight, ArrowUpRight } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import type { QuantitativeInsight } from "@/types/market"
import { cn } from "@/utils/cn"
import { formatDateTime } from "@/utils/format"

interface InsightCardProps {
  insight: QuantitativeInsight
}

export function InsightCard({ insight }: InsightCardProps) {
  const DirectionIcon =
    insight.direction === "positive"
      ? ArrowUpRight
      : insight.direction === "negative"
        ? ArrowDownRight
        : ArrowRight
  const variant =
    insight.severity === "extreme" || insight.severity === "high"
      ? "negative"
      : insight.severity === "notable"
        ? "warning"
        : "neutral"
  return (
    <Card className="overflow-hidden">
      <CardContent className="p-3">
        <div className="flex items-start gap-2">
          <span
            className={cn("mt-0.5 rounded p-1", {
              "bg-emerald-950 text-emerald-400": insight.direction === "positive",
              "bg-red-950 text-red-400": insight.direction === "negative",
              "bg-secondary text-muted-foreground": insight.direction === "neutral",
            })}
          >
            <DirectionIcon className="size-3.5" aria-hidden="true" />
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge variant={variant}>{insight.severity}</Badge>
              <span className="font-mono text-[9px] tracking-wider text-muted-foreground uppercase">
                {insight.insight_type.replaceAll("_", " ")}
              </span>
            </div>
            <h3 className="mt-2 text-xs leading-relaxed font-semibold">{insight.headline}</h3>
          </div>
        </div>
        <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">{insight.explanation}</p>
        <div className="mt-3 flex items-center justify-between border-t pt-2 text-[9px] text-muted-foreground">
          <span className="inline-flex items-center gap-1 font-mono">
            <Activity className="size-3" aria-hidden="true" /> Strength {insight.strength_score.toFixed(0)}/100
          </span>
          <span>{insight.historical_window}</span>
        </div>
        <p className="mt-1 truncate font-mono text-[9px] text-muted-foreground">
          {insight.data_quality} · {formatDateTime(insight.timestamp)}
        </p>
      </CardContent>
    </Card>
  )
}

