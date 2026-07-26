import { Button } from "@/components/ui/button"

export const TIMEFRAMES = ["1M", "3M", "6M", "1Y", "5Y"] as const
export type Timeframe = (typeof TIMEFRAMES)[number]

interface TimeframeSelectorProps {
  value: Timeframe
  onChange: (value: Timeframe) => void
}

export function TimeframeSelector({ value, onChange }: TimeframeSelectorProps) {
  return (
    <div className="flex items-center gap-1" aria-label="Chart timeframe">
      {TIMEFRAMES.map((timeframe) => (
        <Button
          key={timeframe}
          size="sm"
          variant={value === timeframe ? "secondary" : "ghost"}
          aria-pressed={value === timeframe}
          onClick={() => onChange(timeframe)}
        >
          {timeframe}
        </Button>
      ))}
    </div>
  )
}

