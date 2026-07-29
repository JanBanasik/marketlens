import { InsightCard } from "@/components/insight-card"
import { CardTitle } from "@/components/ui/card"
import type { InsightResponse } from "@/types/market"

interface InsightsPanelProps {
  response: InsightResponse
}

export function InsightsPanel({ response }: InsightsPanelProps) {
  return (
    <section aria-labelledby="quantitative-insights-heading">
      <div className="mb-2 px-1 py-1">
        <CardTitle id="quantitative-insights-heading">Quantitative insights</CardTitle>
        <p className="mt-1 text-[9px] text-muted-foreground">
          {response.insights.length} deterministic signals · evidence-backed · not advice
        </p>
      </div>
      <div className="space-y-2 py-3">
        {response.insights.map((insight) => (
          <InsightCard key={insight.insight_type} insight={insight} />
        ))}
      </div>
    </section>
  )
}
