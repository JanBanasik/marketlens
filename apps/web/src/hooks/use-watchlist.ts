import { useCallback, useState } from "react"

const STORAGE_KEY = "marketlens.watchlist.v1"
const DEFAULT_WATCHLIST = ["AAPL", "MSFT", "NVDA", "SPY"]

function loadWatchlist(): string[] {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    if (!value) return DEFAULT_WATCHLIST
    const parsed: unknown = JSON.parse(value)
    return Array.isArray(parsed) && parsed.every((item) => typeof item === "string")
      ? parsed
      : DEFAULT_WATCHLIST
  } catch {
    return DEFAULT_WATCHLIST
  }
}

export function useWatchlist() {
  const [symbols, setSymbols] = useState<string[]>(loadWatchlist)

  const update = useCallback((next: string[]) => {
    setSymbols(next)
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
  }, [])

  const add = useCallback(
    (symbol: string) => {
      const normalized = symbol.toUpperCase()
      if (!symbols.includes(normalized)) update([...symbols, normalized])
    },
    [symbols, update],
  )

  const remove = useCallback(
    (symbol: string) => update(symbols.filter((item) => item !== symbol)),
    [symbols, update],
  )

  const move = useCallback(
    (symbol: string, direction: -1 | 1) => {
      const index = symbols.indexOf(symbol)
      const target = index + direction
      if (index < 0 || target < 0 || target >= symbols.length) return
      const next = [...symbols]
      ;[next[index], next[target]] = [next[target]!, next[index]!]
      update(next)
    },
    [symbols, update],
  )

  return { symbols, add, remove, move }
}
