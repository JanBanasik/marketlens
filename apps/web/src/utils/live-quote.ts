import type { LiveStreamMessage, Quote, QuoteTick } from "@/types/market"

const SAFE_SYMBOL = /^[A-Z0-9.^=_-]{1,15}$/

function isNullablePositiveNumber(value: unknown): boolean {
  return value === null || (typeof value === "number" && Number.isFinite(value) && value > 0)
}

export function parseLiveStreamMessage(value: unknown): LiveStreamMessage | null {
  if (typeof value !== "object" || value === null || !("type" in value)) return null
  const candidate = value as Record<string, unknown>
  if (
    candidate.type === "quote_tick" &&
    candidate.source_id === "alpaca" &&
    candidate.source_url === "https://alpaca.markets/data" &&
    typeof candidate.symbol === "string" &&
    SAFE_SYMBOL.test(candidate.symbol) &&
    typeof candidate.price === "number" &&
    Number.isFinite(candidate.price) &&
    candidate.price > 0 &&
    isNullablePositiveNumber(candidate.bid_price) &&
    isNullablePositiveNumber(candidate.ask_price) &&
    typeof candidate.timestamp === "string" &&
    Number.isFinite(Date.parse(candidate.timestamp)) &&
    (candidate.event_kind === "trade" || candidate.event_kind === "quote") &&
    typeof candidate.provider === "string" &&
    candidate.provider.length > 0 &&
    candidate.data_kind === "real_time"
  ) {
    return candidate as unknown as QuoteTick
  }
  if (
    candidate.type === "stream_status" &&
    typeof candidate.state === "string" &&
    ["idle", "connecting", "connected", "reconnecting", "unavailable"].includes(
      candidate.state,
    ) &&
    typeof candidate.timestamp === "string" &&
    Number.isFinite(Date.parse(candidate.timestamp)) &&
    Array.isArray(candidate.symbols) &&
    candidate.symbols.every((symbol) => typeof symbol === "string" && SAFE_SYMBOL.test(symbol)) &&
    (candidate.message === null || typeof candidate.message === "string") &&
    (candidate.retry_in_seconds === null ||
      (typeof candidate.retry_in_seconds === "number" &&
        Number.isFinite(candidate.retry_in_seconds) &&
        candidate.retry_in_seconds >= 0))
  ) {
    return candidate as unknown as LiveStreamMessage
  }
  return null
}

export function applyQuoteTick(current: Quote | undefined, tick: QuoteTick): Quote | undefined {
  if (!current || current.symbol !== tick.symbol) return current
  if (Date.parse(tick.timestamp) < Date.parse(current.timestamp)) return current
  const absoluteChange = tick.price - current.previous_close
  return {
    ...current,
    current_price: tick.price,
    absolute_change: absoluteChange,
    percentage_change:
      current.previous_close === 0 ? 0 : (absoluteChange / current.previous_close) * 100,
    timestamp: tick.timestamp,
    status: {
      source_id: tick.source_id,
      source_url: tick.source_url,
      provider: tick.provider,
      latest_observation: tick.timestamp,
      data_kind: "real_time",
      original_data_kind: null,
      availability: "available",
      exchange_timezone: current.status.exchange_timezone,
      cache_created_at: null,
      cache_age_seconds: 0,
      stale: false,
      synthetic: false,
    },
  }
}
