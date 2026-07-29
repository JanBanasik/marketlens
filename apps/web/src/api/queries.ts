import { queryOptions } from "@tanstack/react-query"

import { apiGet } from "@/api/client"
import type {
  AnalyticsSnapshot,
  CompanyProfile,
  HistorySeries,
  InsightResponse,
  InstrumentSearchResult,
  MarketEventResponse,
  MarketOverview,
  NewsResponse,
  Quote,
} from "@/types/market"

const quotePollInterval = (): number | false =>
  document.visibilityState === "visible" ? 20_000 : false

export const quoteQueryKey = (symbol: string) => ["quote", symbol] as const

export const quoteQuery = (symbol: string) =>
  queryOptions({
    queryKey: quoteQueryKey(symbol),
    queryFn: ({ signal }) => apiGet<Quote>(`/api/v1/quotes/${encodeURIComponent(symbol)}`, signal),
    staleTime: 15_000,
    refetchInterval: quotePollInterval,
  })

export const profileQuery = (symbol: string) =>
  queryOptions({
    queryKey: ["profile", symbol],
    queryFn: ({ signal }) =>
      apiGet<CompanyProfile>(`/api/v1/profiles/${encodeURIComponent(symbol)}`, signal),
    staleTime: 60 * 60_000,
  })

export const historyQuery = (symbol: string) =>
  queryOptions({
    queryKey: ["history", symbol, "1d"],
    queryFn: ({ signal }) =>
      apiGet<HistorySeries>(`/api/v1/history/${encodeURIComponent(symbol)}?interval=1d`, signal),
    staleTime: 5 * 60_000,
  })

export const analyticsQuery = (symbol: string, benchmark = "SPY") =>
  queryOptions({
    queryKey: ["analytics", symbol, benchmark],
    queryFn: ({ signal }) =>
      apiGet<AnalyticsSnapshot>(
        `/api/v1/analytics/${encodeURIComponent(symbol)}?benchmark=${encodeURIComponent(benchmark)}`,
        signal,
      ),
    staleTime: 5 * 60_000,
  })

export const insightsQuery = (symbol: string, benchmark = "SPY") =>
  queryOptions({
    queryKey: ["insights", symbol, benchmark],
    queryFn: ({ signal }) =>
      apiGet<InsightResponse>(
        `/api/v1/insights/${encodeURIComponent(symbol)}?benchmark=${encodeURIComponent(benchmark)}`,
        signal,
      ),
    staleTime: 5 * 60_000,
  })

export const newsQuery = (symbol?: string) =>
  queryOptions({
    queryKey: ["news", symbol ?? "market"],
    queryFn: ({ signal }) =>
      apiGet<NewsResponse>(
        `/api/v1/news?limit=20${symbol ? `&symbol=${encodeURIComponent(symbol)}` : ""}`,
        signal,
      ),
    staleTime: 5 * 60_000,
  })

export const eventsQuery = (symbol?: string) =>
  queryOptions({
    queryKey: ["market-events", symbol ?? "market"],
    queryFn: ({ signal }) =>
      apiGet<MarketEventResponse>(
        `/api/v1/events?limit=40${symbol ? `&symbol=${encodeURIComponent(symbol)}` : ""}`,
        signal,
      ),
    staleTime: 5 * 60_000,
  })

export const overviewQuery = queryOptions({
  queryKey: ["market-overview"],
  queryFn: ({ signal }) => apiGet<MarketOverview>("/api/v1/market/overview", signal),
  staleTime: 60_000,
})

export const searchQuery = (query: string) =>
  queryOptions({
    queryKey: ["instrument-search", query],
    queryFn: ({ signal }) =>
      apiGet<InstrumentSearchResult[]>(
        `/api/v1/instruments/search?query=${encodeURIComponent(query)}`,
        signal,
      ),
    enabled: query.length > 0,
    staleTime: 5 * 60_000,
  })
