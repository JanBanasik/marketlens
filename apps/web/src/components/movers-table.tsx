import { AppLink } from "@/components/app-link"
import { Card, CardHeader, CardTitle } from "@/components/ui/card"
import type { components } from "@/types/generated"
import { cn } from "@/utils/cn"
import { formatPercent, formatPrice } from "@/utils/format"

type Mover = components["schemas"]["MarketMover"]

interface MoversTableProps {
  title: string
  movers: Mover[]
}

export function MoversTable({ title, movers }: MoversTableProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <div className="divide-y">
        {movers.map((mover) => (
          <AppLink
            key={mover.symbol}
            to={`/security/${mover.symbol}`}
            className="grid grid-cols-[1fr_auto_auto] gap-3 px-4 py-2.5 hover:bg-accent/50"
          >
            <span>
              <span className="block font-mono text-xs font-semibold">{mover.symbol}</span>
              <span className="block truncate text-[9px] text-muted-foreground">{mover.name}</span>
            </span>
            <span className="metric-number text-xs">{formatPrice(mover.price)}</span>
            <span
              className={cn(
                "metric-number w-16 text-right text-xs",
                mover.percentage_change >= 0 ? "text-emerald-400" : "text-red-400",
              )}
            >
              {formatPercent(mover.percentage_change)}
            </span>
          </AppLink>
        ))}
      </div>
    </Card>
  )
}
