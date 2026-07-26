import { createContext } from "react"

import type { useWatchlist } from "@/hooks/use-watchlist"

export type WatchlistState = ReturnType<typeof useWatchlist>
export const WatchlistContext = createContext<WatchlistState | null>(null)

