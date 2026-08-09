import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { StatisticalContext } from "@/components/statistical-context"
import type { AnalyticsSnapshot } from "@/types/market"

const analytics: AnalyticsSnapshot = {
  symbol: "AAPL",
  benchmark: "QQQ",
  observation_count: 1_260,
  latest_return: -0.02,
  latest_return_percentile: 4.5,
  comparable_move_frequency: 0.075,
  realized_volatility: 0.31,
  volatility_percentile: 92.4,
  current_drawdown: -0.08,
  maximum_drawdown: -0.3,
  drawdown_duration: 18,
  maximum_drawdown_duration: 120,
  distance_from_52_week_high: -0.12,
  momentum_returns: { "5": 0.04, "20": -0.02, "60": 0.08, "252": 0.15 },
  moving_average_distance: { "20": 0.03, "50": 0.01, "200": -0.04 },
  volume_zscore: 1.2,
  volume_percentile: 78,
  rolling_beta: 1.2,
  previous_beta: 0.9,
  rolling_correlation: 0.5,
  previous_correlation: 0.7,
  benchmark_relative_return: 0.06,
  drawdown_series: [],
  volatility_series: [],
  relative_performance_series: [],
  status: {
    source_id: "mock",
    source_url: "https://example.com",
    provider: "Mock provider",
    latest_observation: "2026-08-08T20:00:00Z",
    data_kind: "simulated",
    exchange_timezone: "America/New_York",
    synthetic: true,
  },
}

describe("StatisticalContext", () => {
  it("surfaces momentum, risk, and benchmark-relative evidence", () => {
    render(<StatisticalContext analytics={analytics} />)

    expect(screen.getByText("Benchmark QQQ")).toBeInTheDocument()
    expect(screen.getByText("+4.00%")).toBeInTheDocument()
    expect(screen.getByText("-30.00%")).toBeInTheDocument()
    expect(screen.getByText("7.5%")).toBeInTheDocument()
    expect(screen.getByText("+0.30")).toBeInTheDocument()
    expect(screen.getByText("-0.20")).toBeInTheDocument()
    expect(screen.getByText(/1,260 aligned daily observations/i)).toBeInTheDocument()
  })
})
