import { useContext } from "react"

import { WatchlistContext, type WatchlistState } from "@/stores/watchlist-store"

export function useWatchlistContext(): WatchlistState {
  const value = useContext(WatchlistContext)
  if (!value) throw new Error("useWatchlistContext must be used inside WatchlistProvider")
  return value
}
