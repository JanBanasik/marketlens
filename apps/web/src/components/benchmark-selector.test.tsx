import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { BenchmarkSelector, benchmarkFromSearch } from "@/components/benchmark-selector"

describe("BenchmarkSelector", () => {
  it("announces the active benchmark and handles a benchmark change", () => {
    const onChange = vi.fn()
    render(
      <BenchmarkSelector value="SPY" onChange={onChange} observationCount={1_260} />,
    )

    expect(screen.getByRole("button", { name: /SPY/i })).toHaveAttribute(
      "aria-pressed",
      "true",
    )
    expect(screen.getByText("1,260 aligned sessions")).toBeInTheDocument()

    fireEvent.click(screen.getByRole("button", { name: /QQQ/i }))

    expect(onChange).toHaveBeenCalledWith("QQQ")
  })

  it("exposes the refresh state to assistive technology", () => {
    render(<BenchmarkSelector value="IWM" onChange={() => undefined} isRefreshing />)

    const refreshStatus = screen.getByText("Updating")
    expect(refreshStatus).toBeInTheDocument()
    expect(refreshStatus).toHaveAttribute("aria-live", "polite")
  })

  it("normalizes supported URL values and rejects unsupported benchmarks", () => {
    expect(benchmarkFromSearch("?benchmark=qqq")).toBe("QQQ")
    expect(benchmarkFromSearch("?benchmark=BTCUSD")).toBe("SPY")
    expect(benchmarkFromSearch("")).toBe("SPY")
  })
})
