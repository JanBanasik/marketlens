import { describe, expect, it } from "vitest"

import type { Quote, QuoteTick } from "@/types/market"
import { applyQuoteTick, parseLiveStreamMessage } from "@/utils/live-quote"

const quote: Quote = {
  symbol: "AAPL",
  current_price: 100,
  absolute_change: 2,
  percentage_change: 2.040816,
  open: 99,
  high: 102,
  low: 98,
  previous_close: 98,
  volume: 1_000,
  timestamp: "2026-07-27T16:00:00Z",
  currency: "USD",
  exchange: "IEX single-exchange feed",
  status: {
    source_id: "alpaca",
    source_url: "https://alpaca.markets/data",
    provider: "Alpaca IEX",
    latest_observation: "2026-07-27T16:00:00Z",
    data_kind: "cached",
    original_data_kind: "real_time",
    availability: "available",
    exchange_timezone: "America/New_York",
    cache_created_at: "2026-07-27T16:00:01Z",
    cache_age_seconds: 5,
    stale: false,
    synthetic: false,
  },
}

const tick: QuoteTick = {
  type: "quote_tick",
  source_id: "alpaca",
  source_url: "https://alpaca.markets/data",
  symbol: "AAPL",
  price: 101,
  bid_price: 100.99,
  ask_price: 101.01,
  timestamp: "2026-07-27T17:00:00Z",
  event_kind: "quote",
  provider: "Alpaca IEX",
  data_kind: "real_time",
}

describe("live quote updates", () => {
  it("normalizes a stream tick into the existing REST quote cache", () => {
    const updated = applyQuoteTick(quote, tick)
    expect(updated?.current_price).toBe(101)
    expect(updated?.absolute_change).toBe(3)
    expect(updated?.percentage_change).toBeCloseTo((3 / 98) * 100)
    expect(updated?.status).toMatchObject({
      source_id: "alpaca",
      provider: "Alpaca IEX",
      data_kind: "real_time",
      cache_age_seconds: 0,
      stale: false,
    })
  })

  it("ignores out-of-order or malformed updates", () => {
    expect(
      applyQuoteTick(quote, { ...tick, timestamp: "2026-07-27T15:59:59Z" }),
    ).toBe(quote)
    expect(parseLiveStreamMessage({ type: "quote_tick", symbol: "AAPL", price: -1 })).toBeNull()
    expect(parseLiveStreamMessage("not-json-object")).toBeNull()
  })

  it("rejects malformed stream symbols, timestamps, and quote fields", () => {
    expect(
      parseLiveStreamMessage({
        ...tick,
        symbol: "AAPL/..",
        timestamp: "not-a-date",
        bid_price: "100",
      }),
    ).toBeNull()
  })
})
