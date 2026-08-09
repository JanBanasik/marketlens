import { RefreshCw, Scale } from "lucide-react"

import { Button } from "@/components/ui/button"
import { cn } from "@/utils/cn"

const BENCHMARKS = [
  { symbol: "SPY", name: "S&P 500" },
  { symbol: "QQQ", name: "Nasdaq 100" },
  { symbol: "IWM", name: "Russell 2000" },
  { symbol: "DIA", name: "Dow 30" },
] as const

export type BenchmarkSymbol = (typeof BENCHMARKS)[number]["symbol"]

const benchmarkSymbols = new Set<string>(BENCHMARKS.map(({ symbol }) => symbol))

export const isBenchmarkSymbol = (value: string): value is BenchmarkSymbol =>
  benchmarkSymbols.has(value)

export const benchmarkFromSearch = (search: string): BenchmarkSymbol => {
  const requested = new URLSearchParams(search).get("benchmark")?.toUpperCase()
  return requested && isBenchmarkSymbol(requested) ? requested : "SPY"
}

interface BenchmarkSelectorProps {
  value: BenchmarkSymbol
  onChange: (value: BenchmarkSymbol) => void
  isRefreshing?: boolean
  observationCount?: number
}

export function BenchmarkSelector({
  value,
  onChange,
  isRefreshing = false,
  observationCount,
}: BenchmarkSelectorProps) {
  return (
    <section
      className="flex min-w-0 flex-wrap items-center justify-between gap-3 rounded-lg border bg-card px-3 py-2.5 xl:col-span-2"
      aria-labelledby="analysis-context-heading"
    >
      <div className="flex min-w-0 items-center gap-2.5">
        <span className="rounded-md bg-sky-950/60 p-1.5 text-sky-400">
          <Scale className="size-4" aria-hidden="true" />
        </span>
        <div className="min-w-0">
          <h2 id="analysis-context-heading" className="text-[10px] font-semibold tracking-[0.12em] uppercase">
            Analysis benchmark
          </h2>
          <p className="mt-0.5 truncate text-[10px] text-muted-foreground">
            Recalculates relative return, beta, correlation, and benchmark-sensitive insights
          </p>
        </div>
      </div>

      <div className="flex min-w-0 flex-wrap items-center justify-end gap-2">
        <div className="flex items-center gap-1" role="group" aria-label="Analysis benchmark">
          {BENCHMARKS.map((benchmark) => (
            <Button
              key={benchmark.symbol}
              size="sm"
              variant={value === benchmark.symbol ? "secondary" : "ghost"}
              aria-pressed={value === benchmark.symbol}
              title={benchmark.name}
              onClick={() => onChange(benchmark.symbol)}
            >
              <span className="font-mono">{benchmark.symbol}</span>
              <span className="hidden text-[9px] text-muted-foreground lg:inline">
                {benchmark.name}
              </span>
            </Button>
          ))}
        </div>
        <span
          className={cn(
            "inline-flex min-w-24 items-center justify-end gap-1 font-mono text-[9px] text-muted-foreground",
            isRefreshing && "text-sky-400",
          )}
          aria-live="polite"
        >
          {isRefreshing ? (
            <>
              <RefreshCw className="size-3 animate-spin" aria-hidden="true" /> Updating
            </>
          ) : observationCount ? (
            `${observationCount.toLocaleString()} aligned sessions`
          ) : (
            "Daily observations"
          )}
        </span>
      </div>
    </section>
  )
}
