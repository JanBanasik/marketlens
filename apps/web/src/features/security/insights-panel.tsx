import { InsightCard } from "@/components/insight-card"
import { CardHeader, CardTitle } from "@/components/ui/card"
import type { InsightResponse } from "@/types/market"

interface InsightsPanelProps {
  response: InsightResponse
}

export function InsightsPanel({ response }: InsightsPanelProps) {
  return (
    <section>
      <CardHeader className="sticky top-12 z-10 bg-background/95 px-0 backdrop-blur">
        <div>
          <CardTitle>Quantitative insights</CardTitle>
          <p className="mt-1 text-[9px] text-muted-foreground">Deterministic · evidence-backed · not advice</p>
        </div>
        <span className="font-mono text-[10px] text-muted-foreground">{response.insights.length}</span>
      </CardHeader>
      <div className="space-y-2 py-3">
        {response.insights.map((insight) => (
          <InsightCard key={insight.insight_type} insight={insight} />
        ))}
      </div>
    </section>
  )
}

