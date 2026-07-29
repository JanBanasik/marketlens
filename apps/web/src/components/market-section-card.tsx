import { CircleSlash } from "lucide-react"

import { AppLink } from "@/components/app-link"
import { MarketStatusBadge } from "@/components/market-status-badge"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import type { components } from "@/types/generated"
import { cn } from "@/utils/cn"
import { formatPercent, formatPrice } from "@/utils/format"

interface MarketSectionCardProps {
  section: components["schemas"]["MarketSection"]
}

export function MarketSectionCard({ section }: MarketSectionCardProps) {
  const quotes = section.quotes ?? []
  return (
    <Card>
      <CardHeader>
        <CardTitle>{section.name}</CardTitle>
        <span className="font-mono text-[9px] text-muted-foreground">
          {section.supported ? `${quotes.length} instruments` : "unsupported"}
        </span>
      </CardHeader>
      {section.supported ? (
        <div className="divide-y">
          {quotes.map((quote) => (
            <AppLink
              key={quote.symbol}
              to={`/security/${quote.symbol}`}
              className="grid grid-cols-[1fr_auto_auto] items-center gap-3 px-4 py-2.5 transition-colors hover:bg-accent/50"
            >
              <div>
                <p className="font-mono text-xs font-semibold">{quote.symbol}</p>
                <MarketStatusBadge status={quote.status} />
              </div>
              <span className="metric-number text-xs">{formatPrice(quote.current_price, quote.currency)}</span>
              <span
                className={cn(
                  "metric-number w-16 text-right text-xs",
                  quote.percentage_change >= 0 ? "text-emerald-400" : "text-red-400",
                )}
              >
                {formatPercent(quote.percentage_change)}
              </span>
            </AppLink>
          ))}
          {section.reason ? (
            <p className="px-4 py-2 text-[9px] leading-relaxed text-muted-foreground">{section.reason}</p>
          ) : null}
        </div>
      ) : (
        <CardContent className="flex min-h-28 items-center gap-3">
          <CircleSlash className="size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
          <p className="text-xs leading-relaxed text-muted-foreground">{section.reason}</p>
        </CardContent>
      )}
    </Card>
  )
}
