import { useQueryClient } from "@tanstack/react-query"
import { useEffect, useMemo, useState, type PropsWithChildren } from "react"

import { apiWebSocketUrl } from "@/api/client"
import { quoteQueryKey } from "@/api/queries"
import { useRouter } from "@/hooks/use-router"
import { useWatchlistContext } from "@/hooks/use-watchlist-context"
import { LiveStreamContext } from "@/stores/live-stream-store"
import type { LiveStreamState, Quote } from "@/types/market"
import { applyQuoteTick, parseLiveStreamMessage } from "@/utils/live-quote"

const MAX_RECONNECT_SECONDS = 30

export function LiveStreamProvider({ children }: PropsWithChildren) {
  const queryClient = useQueryClient()
  const { pathname } = useRouter()
  const { symbols: watchedSymbols } = useWatchlistContext()
  const activeMatch = /^\/security\/([A-Za-z0-9.^=_-]{1,15})$/.exec(pathname)
  const activeSymbol = activeMatch?.[1]?.toUpperCase()
  const symbolKey = [...new Set([...(activeSymbol ? [activeSymbol] : []), ...watchedSymbols])]
    .slice(0, 30)
    .sort()
    .join(",")
  const [state, setState] = useState<LiveStreamState>(symbolKey ? "connecting" : "idle")

  useEffect(() => {
    if (!symbolKey) {
      setState("idle")
      return
    }

    let disposed = false
    let socket: WebSocket | null = null
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null
    let reconnectAttempt = 0
    let permanentlyUnavailable = false

    const connect = () => {
      if (disposed) return
      setState(reconnectAttempt === 0 ? "connecting" : "reconnecting")
      const url = new URL(apiWebSocketUrl("/api/v1/stream/quotes"))
      url.searchParams.set("symbols", symbolKey)
      socket = new WebSocket(url)

      socket.onmessage = (event) => {
        let decoded: unknown
        try {
          decoded = JSON.parse(String(event.data))
        } catch {
          return
        }
        const message = parseLiveStreamMessage(decoded)
        if (!message) return
        if (message.type === "stream_status") {
          setState(message.state)
          permanentlyUnavailable = message.state === "unavailable"
          if (message.state === "connected") reconnectAttempt = 0
          return
        }
        queryClient.setQueryData<Quote>(quoteQueryKey(message.symbol), (current) =>
          applyQuoteTick(current, message),
        )
      }

      socket.onclose = (event) => {
        socket = null
        if (disposed || permanentlyUnavailable || event.code === 1008) return
        reconnectAttempt += 1
        setState("reconnecting")
        const delay = Math.min(MAX_RECONNECT_SECONDS, 2 ** Math.min(reconnectAttempt, 5)) * 1000
        reconnectTimer = setTimeout(connect, delay)
      }

      socket.onerror = () => {
        if (!disposed) setState("reconnecting")
      }
    }

    connect()
    return () => {
      disposed = true
      if (reconnectTimer) clearTimeout(reconnectTimer)
      socket?.close(1000, "Subscription changed")
    }
  }, [queryClient, symbolKey])

  const value = useMemo(
    () => ({ state, symbolCount: symbolKey ? symbolKey.split(",").length : 0 }),
    [state, symbolKey],
  )
  return <LiveStreamContext value={value}>{children}</LiveStreamContext>
}
