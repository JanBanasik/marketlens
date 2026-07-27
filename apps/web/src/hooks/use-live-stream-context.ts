import { use } from "react"

import { LiveStreamContext, type LiveStreamContextValue } from "@/stores/live-stream-store"

export function useLiveStreamContext(): LiveStreamContextValue {
  const context = use(LiveStreamContext)
  if (!context) throw new Error("useLiveStreamContext must be used within LiveStreamProvider")
  return context
}
