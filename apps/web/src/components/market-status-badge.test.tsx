import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { MarketStatusBadge } from "@/components/market-status-badge"
import type { MarketDataStatus } from "@/types/market"

const status: MarketDataStatus = {
  source_id: "marketlens_mock",
  source_url: "https://github.com/JanBanasik/marketlens",
  provider: "MarketLens Synthetic",
  latest_observation: "2026-07-24T20:00:00Z",
  data_kind: "simulated",
  availability: "available",
  exchange_timezone: "America/New_York",
  cache_age_seconds: 0,
  stale: false,
  synthetic: true,
}

describe("MarketStatusBadge", () => {
  it("never labels synthetic data as live", () => {
    render(<MarketStatusBadge status={status} />)
    expect(screen.getByText("simulated")).toBeInTheDocument()
    expect(screen.queryByText(/real time/i)).not.toBeInTheDocument()
  })

  it("makes stale cached data explicit", () => {
    render(
      <MarketStatusBadge
        status={{
          ...status,
          data_kind: "cached",
          original_data_kind: "simulated",
          stale: true,
        }}
      />,
    )
    expect(screen.getByText("stale cache")).toBeInTheDocument()
  })
})
