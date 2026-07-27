import { Badge } from "@/components/ui/badge"
import type { MarketDataStatus } from "@/types/market"

interface MarketStatusBadgeProps {
  status: MarketDataStatus
}

export function MarketStatusBadge({ status }: MarketStatusBadgeProps) {
  const variant = status.stale
    ? "warning"
    : status.data_kind === "real_time"
      ? "positive"
      : status.synthetic
        ? "info"
        : "neutral"
  const label = status.stale
    ? "stale cache"
    : status.data_kind === "cached" && status.original_data_kind
      ? `cached ${status.original_data_kind.replaceAll("_", " ")}`
      : status.data_kind.replaceAll("_", " ")
  return <Badge variant={variant}>{label}</Badge>
}
