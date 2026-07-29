import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { MarketEventStream } from "@/components/market-event-stream"
import type { MarketEventResponse } from "@/types/market"

const response: MarketEventResponse = {
  events: [
    {
      id: "news-1",
      event_type: "news",
      title: "Provider market update",
      summary: "Here&#39;s a normalized provider-reported market update.",
      occurred_at: "2026-07-29T18:30:00Z",
      published_at: "2026-07-29T18:30:00Z",
      related_symbols: [],
      importance: "medium",
      source_name: "Example provider",
      canonical_url: "https://example.com/news-1",
      provenance: {
        source_id: "example_provider",
        source_url: "https://example.com",
        data_kind: "delayed",
        quality: "provider_reported",
      },
    },
    {
      id: "filing-1",
      event_type: "filing",
      title: "Issuer files a Form 8-K",
      summary: "An official issuer filing was published.",
      occurred_at: "2026-07-29T17:00:00Z",
      published_at: "2026-07-29T17:00:00Z",
      related_symbols: [],
      importance: "high",
      source_name: "SEC EDGAR",
      canonical_url: "https://www.sec.gov/example",
      provenance: {
        source_id: "sec_edgar",
        source_url: "https://www.sec.gov",
        data_kind: "delayed",
        quality: "primary_source",
      },
    },
  ],
  sources: [
    {
      source_id: "example_provider",
      source_name: "Example provider",
      state: "available",
      event_count: 1,
      rate_limit_policy: "provider_managed",
    },
    {
      source_id: "sec_edgar",
      source_name: "SEC EDGAR",
      state: "available",
      event_count: 1,
      rate_limit_policy: "sec_fair_access",
    },
  ],
  partial: false,
  cache: { hit: false, ttl_seconds: 300, created_at: null, age_seconds: 0 },
}

describe("MarketEventStream", () => {
  it("filters normalized events and identifies primary sources", () => {
    render(<MarketEventStream response={response} symbol="AAPL" />)

    expect(screen.getByText("Provider market update")).toBeInTheDocument()
    expect(screen.getByText("Here's a normalized provider-reported market update.")).toBeInTheDocument()
    expect(screen.getByText("Issuer files a Form 8-K")).toBeInTheDocument()

    fireEvent.click(screen.getByRole("button", { name: /Filings 1/i }))

    expect(screen.queryByText("Provider market update")).not.toBeInTheDocument()
    expect(screen.getByText("Issuer files a Form 8-K")).toBeInTheDocument()
    expect(screen.getByText("Primary source")).toBeInTheDocument()
  })

  it("renders an explicit empty state for an event category with no data", () => {
    render(<MarketEventStream response={response} />)

    fireEvent.click(screen.getByRole("button", { name: /Corporate 0/i }))

    expect(screen.getByText("No matching events")).toBeInTheDocument()
    expect(screen.getByText(/No corporate events are available/)).toBeInTheDocument()
  })
})
