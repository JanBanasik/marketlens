import { describe, expect, it } from "vitest"

import { formatDateTime } from "@/utils/format"

describe("formatDateTime", () => {
  it("uses browser-compatible explicit fields with a timezone", () => {
    expect(() => formatDateTime("2026-07-24T20:00:00Z")).not.toThrow()
    expect(formatDateTime("2026-07-24T20:00:00Z")).toContain("2026")
  })
})
