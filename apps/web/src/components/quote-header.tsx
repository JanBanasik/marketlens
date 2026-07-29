import { Plus, Star } from "lucide-react"

import { ProviderStatus } from "@/components/provider-status"
import { Button } from "@/components/ui/button"
import type { CompanyProfile, Quote } from "@/types/market"
import { cn } from "@/utils/cn"
import { formatCompact, formatPercent, formatPrice } from "@/utils/format"

interface QuoteHeaderProps {
  quote: Quote
  profile?: CompanyProfile
  watched: boolean
  onToggleWatch: () => void
}

export function QuoteHeader({ quote, profile, watched, onToggleWatch }: QuoteHeaderProps) {
  const positive = quote.percentage_change >= 0
  return (
    <section className="border-b bg-card/40 px-4 py-4 xl:px-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-baseline gap-2">
            <h1 className="font-mono text-xl font-bold tracking-tight">{quote.symbol}</h1>
            <p className="text-sm text-muted-foreground">{profile?.name ?? quote.exchange}</p>
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-3">
            <span className="metric-number text-3xl font-semibold">
              {formatPrice(quote.current_price, quote.currency)}
            </span>
            <span
              className={cn(
                "metric-number text-base font-semibold",
                positive ? "text-emerald-400" : "text-red-400",
              )}
            >
              {positive ? "+" : ""}
              {quote.absolute_change.toFixed(2)} ({formatPercent(quote.percentage_change)})
            </span>
          </div>
          <div className="mt-2">
            <ProviderStatus status={quote.status} />
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="hidden grid-cols-4 gap-x-5 text-right xl:grid">
            {[
              ["Open", quote.open.toFixed(2)],
              ["High", quote.high.toFixed(2)],
              ["Low", quote.low.toFixed(2)],
              ["Volume", formatCompact(quote.volume)],
            ].map(([label, value]) => (
              <div key={label}>
                <p className="text-[9px] tracking-widest text-muted-foreground uppercase">{label}</p>
                <p className="metric-number mt-1 text-xs">{value}</p>
              </div>
            ))}
          </div>
          <Button
            variant={watched ? "secondary" : "outline"}
            size="sm"
            onClick={onToggleWatch}
            aria-pressed={watched}
            aria-label={watched ? `Remove ${quote.symbol} from watchlist` : `Add ${quote.symbol} to watchlist`}
            title={watched ? "Remove from watchlist" : "Add to watchlist"}
          >
            {watched ? <Star className="fill-current" /> : <Plus />}
            {watched ? "Watching" : "Watch"}
          </Button>
        </div>
      </div>
    </section>
  )
}
