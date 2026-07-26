import { useMemo, useState } from "react"

import { CandlestickChart } from "@/components/candlestick-chart"
import { TimeframeSelector, type Timeframe } from "@/components/timeframe-selector"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { VolumeChart } from "@/components/volume-chart"
import type { HistorySeries } from "@/types/market"

const timeframeBars: Record<Timeframe, number> = {
  "1M": 22,
  "3M": 66,
  "6M": 132,
  "1Y": 252,
  "5Y": 1260,
}

interface SecurityChartPanelProps {
  history: HistorySeries
}

export function SecurityChartPanel({ history }: SecurityChartPanelProps) {
  const [timeframe, setTimeframe] = useState<Timeframe>("1Y")
  const visibleBars = useMemo(
    () => history.bars.slice(-timeframeBars[timeframe]),
    [history.bars, timeframe],
  )
  return (
    <Card>
      <CardHeader className="flex-wrap">
        <div>
          <CardTitle>Price & moving averages</CardTitle>
          <p className="mt-1 text-[9px] text-muted-foreground">Daily OHLC · MA20 blue · MA50 amber</p>
        </div>
        <TimeframeSelector value={timeframe} onChange={setTimeframe} />
      </CardHeader>
      <CardContent className="p-0 pt-2">
        <CandlestickChart bars={visibleBars} />
        <div className="border-t px-2 py-1">
          <VolumeChart bars={visibleBars} />
        </div>
      </CardContent>
    </Card>
  )
}

