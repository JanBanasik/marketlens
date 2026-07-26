import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"

import { ErrorPanel } from "@/components/error-panel"

describe("ErrorPanel", () => {
  it("shows a useful error and retries", () => {
    const retry = vi.fn()
    render(<ErrorPanel error={new Error("Provider unavailable")} onRetry={retry} />)
    expect(screen.getByText("Provider unavailable")).toBeInTheDocument()
    fireEvent.click(screen.getByRole("button", { name: /retry/i }))
    expect(retry).toHaveBeenCalledOnce()
  })
})

