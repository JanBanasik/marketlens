import { useQuery } from "@tanstack/react-query"
import { Search } from "lucide-react"
import { useState, type KeyboardEvent } from "react"

import { searchQuery } from "@/api/queries"
import { Input } from "@/components/ui/input"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import { useRouter } from "@/hooks/use-router"
import { cn } from "@/utils/cn"

export function SymbolSearch() {
  const { navigate } = useRouter()
  const [value, setValue] = useState("")
  const [activeIndex, setActiveIndex] = useState(0)
  const debounced = useDebouncedValue(value.trim(), 250)
  const { data = [], isFetching } = useQuery(searchQuery(debounced))
  const open = debounced.length > 0 && value.length > 0

  const select = (symbol: string) => {
    setValue("")
    setActiveIndex(0)
    navigate(`/security/${symbol}`)
  }

  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (!open || data.length === 0) return
    if (event.key === "ArrowDown") {
      event.preventDefault()
      setActiveIndex((current) => Math.min(current + 1, data.length - 1))
    } else if (event.key === "ArrowUp") {
      event.preventDefault()
      setActiveIndex((current) => Math.max(current - 1, 0))
    } else if (event.key === "Enter") {
      event.preventDefault()
      const selected = data[activeIndex]
      if (selected) select(selected.symbol)
    } else if (event.key === "Escape") {
      setValue("")
    }
  }

  return (
    <div className="relative w-full max-w-lg">
      <Search
        className="pointer-events-none absolute top-1/2 left-3 z-10 size-4 -translate-y-1/2 text-muted-foreground"
        aria-hidden="true"
      />
      <Input
        value={value}
        onChange={(event) => {
          setValue(event.target.value)
          setActiveIndex(0)
        }}
        onKeyDown={onKeyDown}
        className="h-8 bg-card pr-14 pl-9 font-mono text-xs"
        placeholder="Search ticker or company…"
        aria-label="Search instruments"
        aria-expanded={open}
        aria-controls="symbol-search-results"
        autoComplete="off"
      />
      <kbd className="pointer-events-none absolute top-1/2 right-2 -translate-y-1/2 rounded border px-1.5 py-0.5 font-mono text-[9px] text-muted-foreground">
        /
      </kbd>
      {open ? (
        <div
          id="symbol-search-results"
          className="absolute top-10 right-0 left-0 z-50 overflow-hidden rounded-md border bg-popover shadow-2xl"
          role="listbox"
        >
          {isFetching && data.length === 0 ? (
            <p className="px-3 py-4 text-xs text-muted-foreground">Searching…</p>
          ) : data.length === 0 ? (
            <p className="px-3 py-4 text-xs text-muted-foreground">No matching instruments.</p>
          ) : (
            data.map((item, index) => (
              <button
                key={`${item.symbol}-${item.exchange}`}
                className={cn(
                  "flex w-full items-center gap-3 border-b px-3 py-2.5 text-left last:border-0",
                  index === activeIndex ? "bg-accent" : "hover:bg-accent/60",
                )}
                role="option"
                aria-selected={index === activeIndex}
                onMouseEnter={() => setActiveIndex(index)}
                onClick={() => select(item.symbol)}
              >
                <span className="w-16 font-mono text-sm font-semibold text-primary">{item.symbol}</span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-xs">{item.name}</span>
                  <span className="block text-[10px] text-muted-foreground">
                    {item.exchange} · {item.asset_type} · {item.currency}
                  </span>
                </span>
              </button>
            ))
          )}
        </div>
      ) : null}
    </div>
  )
}
