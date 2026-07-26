import { useQueries } from "@tanstack/react-query"
import { ChevronDown, ChevronUp, X } from "lucide-react"

import { quoteQuery } from "@/api/queries"
import { AppLink } from "@/components/app-link"
import { Button } from "@/components/ui/button"
import { CardTitle } from "@/components/ui/card"
import { useWatchlistContext } from "@/hooks/use-watchlist-context"
import { useRouter } from "@/hooks/use-router"
import { cn } from "@/utils/cn"
import { formatPercent, formatPrice } from "@/utils/format"

export function Watchlist() {
  const { pathname } = useRouter()
  const activeSymbol = pathname.startsWith("/security/") ? pathname.slice(10).toUpperCase() : null
  const { symbols, remove, move } = useWatchlistContext()
  const quoteResults = useQueries({ queries: symbols.map((symbol) => quoteQuery(symbol)) })

  return (
    <aside className="hidden w-60 shrink-0 border-r bg-background/90 lg:block">
      <div className="sticky top-12 max-h-[calc(100vh-3rem)] overflow-y-auto">
        <div className="flex items-center justify-between border-b px-3 py-3">
          <CardTitle>Watchlist</CardTitle>
          <span className="font-mono text-[10px] text-muted-foreground">{symbols.length}</span>
        </div>
        <div>
          {symbols.map((symbol, index) => {
            const quote = quoteResults[index]?.data
            const change = quote?.percentage_change
            return (
              <div
                key={symbol}
                className={cn(
                  "group border-b px-3 py-2",
                  activeSymbol === symbol && "bg-accent/70",
                )}
              >
                <div className="flex items-center gap-2">
                  <AppLink className="min-w-0 flex-1" to={`/security/${symbol}`}>
                    <span className="block font-mono text-xs font-semibold">{symbol}</span>
                    <span className="metric-number mt-0.5 block truncate text-[11px] text-muted-foreground">
                      {quote ? formatPrice(quote.current_price, quote.currency) : "Loading…"}
                    </span>
                  </AppLink>
                  <span
                    className={cn(
                      "metric-number text-[11px]",
                      change != null && change >= 0 ? "text-emerald-400" : "text-red-400",
                    )}
                  >
                    {formatPercent(change)}
                  </span>
                </div>
                <div className="mt-1 hidden items-center justify-end gap-0.5 group-hover:flex group-focus-within:flex">
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    aria-label={`Move ${symbol} up`}
                    disabled={index === 0}
                    onClick={() => move(symbol, -1)}
                  >
                    <ChevronUp />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-6"
                    aria-label={`Move ${symbol} down`}
                    disabled={index === symbols.length - 1}
                    onClick={() => move(symbol, 1)}
                  >
                    <ChevronDown />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-6 hover:text-red-400"
                    aria-label={`Remove ${symbol}`}
                    onClick={() => remove(symbol)}
                  >
                    <X />
                  </Button>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </aside>
  )
}
