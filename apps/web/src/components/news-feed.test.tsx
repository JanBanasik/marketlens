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
})
