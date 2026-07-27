import { Radio, RadioTower } from "lucide-react"

import { useLiveStreamContext } from "@/hooks/use-live-stream-context"
import { cn } from "@/utils/cn"

const labels = {
  idle: "Live idle",
  connecting: "Connecting live",
  connected: "IEX live",
  reconnecting: "Live reconnecting",
  unavailable: "Live unavailable",
} as const

export function LiveStreamStatus() {
  const { state, symbolCount } = useLiveStreamContext()
  const connected = state === "connected"
  const Icon = connected ? RadioTower : Radio
  return (
    <span
      className="inline-flex items-center gap-1.5 font-mono text-[9px] tracking-wide uppercase"
      title={`${labels[state]} · ${symbolCount} subscribed symbols`}
      role="status"
      aria-live="polite"
    >
      <span
        className={cn(
          "size-1.5 rounded-full",
          connected
            ? "bg-emerald-400 shadow-[0_0_8px_oklch(0.73_0.17_155)]"
            : state === "reconnecting" || state === "connecting"
              ? "animate-pulse bg-amber-400"
              : "bg-muted-foreground",
        )}
        aria-hidden="true"
      />
      <Icon className="size-3" aria-hidden="true" />
      <span className="sr-only">{labels[state]}</span>
      <span className="hidden xl:inline" aria-hidden="true">
        {labels[state]}
      </span>
    </span>
  )
}
