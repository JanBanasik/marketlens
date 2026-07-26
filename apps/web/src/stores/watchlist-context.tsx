import type { PropsWithChildren } from "react"

import { useWatchlist } from "@/hooks/use-watchlist"
import { WatchlistContext } from "@/stores/watchlist-store"

export function WatchlistProvider({ children }: PropsWithChildren) {
  const state = useWatchlist()
  return <WatchlistContext value={state}>{children}</WatchlistContext>
}
