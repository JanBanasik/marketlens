import { createContext } from "react"

import type { LiveStreamState } from "@/types/market"

export interface LiveStreamContextValue {
  state: LiveStreamState
  symbolCount: number
}

export const LiveStreamContext = createContext<LiveStreamContextValue | null>(null)
