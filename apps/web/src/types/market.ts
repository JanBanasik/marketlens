import type { components } from "@/types/generated"

export type AnalyticsSnapshot = components["schemas"]["AnalyticsSnapshot"]
export type CompanyProfile = components["schemas"]["CompanyProfile"]
export type HistorySeries = components["schemas"]["HistorySeries"]
export type InsightResponse = components["schemas"]["InsightResponse"]
export type Instrument = components["schemas"]["Instrument"]
export type InstrumentSearchResult = components["schemas"]["InstrumentSearchResult"]
export type MarketDataStatus = components["schemas"]["MarketDataStatus"]
export type MarketEvent = components["schemas"]["MarketEvent"]
export type MarketEventResponse = components["schemas"]["MarketEventResponse"]
export type MarketEventType = components["schemas"]["MarketEventType"]
export type MarketOverview = components["schemas"]["MarketOverview"]
export type NewsResponse = components["schemas"]["NewsResponse"]
export type OHLCVBar = components["schemas"]["OHLCVBar"]
export type ProvenanceContract = components["schemas"]["ProvenanceContract"]
export type QuantitativeInsight = components["schemas"]["QuantitativeInsight"]
export type Quote = components["schemas"]["Quote"]

export type LiveStreamState = "idle" | "connecting" | "connected" | "reconnecting" | "unavailable"

export interface QuoteTick {
  type: "quote_tick"
  source_id: "alpaca"
  source_url: "https://alpaca.markets/data"
  symbol: string
  price: number
  bid_price: number | null
  ask_price: number | null
  timestamp: string
  event_kind: "trade" | "quote"
  provider: string
  data_kind: "real_time"
}

export interface StreamStatus {
  type: "stream_status"
  state: LiveStreamState
  timestamp: string
  symbols: string[]
  message: string | null
  retry_in_seconds: number | null
}

export type LiveStreamMessage = QuoteTick | StreamStatus
