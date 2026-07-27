import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"

import { NewsFeed } from "@/components/news-feed"

describe("NewsFeed", () => {
  it("renders an explicit empty state without fake headlines", () => {
    render(
      <NewsFeed
        news={{
          articles: [],
          available: false,
          message: "No provider news is available for this selection.",
        }}
      />,
    )
    expect(screen.getByText("No verified news available")).toBeInTheDocument()
    expect(screen.getByText(/No provider news/)).toBeInTheDocument()
  })

  it("identifies official releases as primary sources", () => {
    render(
      <NewsFeed
        news={{
          available: true,
          message: null,
          articles: [
            {
              id: "fed-1",
              title: "Federal Reserve issues a statement",
              source: "Federal Reserve",
              source_id: "federal_reserve",
              published_at: "2026-07-27T18:00:00Z",
              url: "https://www.federalreserve.gov/example.htm",
              summary: null,
              related_symbols: [],
            },
          ],
        }}
      />,
    )
    expect(screen.getByText("Primary source")).toBeInTheDocument()
  })
})
