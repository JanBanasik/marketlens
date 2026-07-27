import { Database, FlaskConical } from "lucide-react"

import { MarketStatusBadge } from "@/components/market-status-badge"
import type { MarketDataStatus } from "@/types/market"
import { formatDateTime } from "@/utils/format"

interface ProviderStatusProps {
  status: MarketDataStatus
}

export function ProviderStatus({ status }: ProviderStatusProps) {
  const Icon = status.synthetic ? FlaskConical : Database
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted-foreground">
      <span className="inline-flex items-center gap-1.5">
        <Icon className="size-3" aria-hidden="true" />
        <a
          className="underline decoration-border underline-offset-2 hover:text-foreground"
          href={status.source_url}
          target="_blank"
          rel="noreferrer"
        >
          {status.provider}
        </a>
      </span>
      <MarketStatusBadge status={status} />
      <span className="font-mono">Observed {formatDateTime(status.latest_observation)}</span>
      <span>{status.exchange_timezone}</span>
      {status.cache_created_at ? (
        <span className="font-mono">Cache age {(status.cache_age_seconds ?? 0).toFixed(1)}s</span>
      ) : null}
    </div>
  )
}
