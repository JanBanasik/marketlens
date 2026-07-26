import {
  CandlestickSeries,
  ColorType,
  createChart,
  LineSeries,
  type CandlestickData,
  type IChartApi,
  type UTCTimestamp,
} from "lightweight-charts"
import { useEffect, useRef } from "react"

import type { OHLCVBar } from "@/types/market"

interface CandlestickChartProps {
  bars: OHLCVBar[]
}

function movingAverage(bars: OHLCVBar[], window: number) {
  return bars.flatMap((bar, index) => {
    if (index + 1 < window) return []
    const sample = bars.slice(index - window + 1, index + 1)
    const value = sample.reduce((sum, item) => sum + item.close, 0) / window
    return [{ time: (Date.parse(bar.timestamp) / 1000) as UTCTimestamp, value }]
  })
}

export function CandlestickChart({ bars }: CandlestickChartProps) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const container = containerRef.current
    if (!container || bars.length === 0) return
    const chart: IChartApi = createChart(container, {
      autoSize: true,
      height: 390,
      layout: {
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: "#8b93a5",
        fontFamily: '"Geist Mono", monospace',
        fontSize: 10,
      },
      grid: {
        vertLines: { color: "rgba(55, 65, 81, 0.25)" },
        horzLines: { color: "rgba(55, 65, 81, 0.25)" },
      },
      rightPriceScale: { borderColor: "#252a34" },
      timeScale: { borderColor: "#252a34", timeVisible: false },
      crosshair: { vertLine: { color: "#667085" }, horzLine: { color: "#667085" } },
    })
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: "#21c47b",
      downColor: "#ef5b5b",
      wickUpColor: "#21c47b",
      wickDownColor: "#ef5b5b",
      borderVisible: false,
    })
    const candleData: CandlestickData<UTCTimestamp>[] = bars.map((bar) => ({
      time: (Date.parse(bar.timestamp) / 1000) as UTCTimestamp,
      open: bar.open,
      high: bar.high,
      low: bar.low,
      close: bar.close,
    }))
    candles.setData(candleData)
    const fast = chart.addSeries(LineSeries, {
      color: "#45a3ff",
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: false,
    })
    const slow = chart.addSeries(LineSeries, {
      color: "#dba94b",
      lineWidth: 1,
      priceLineVisible: false,
      lastValueVisible: false,
    })
    fast.setData(movingAverage(bars, 20))
    slow.setData(movingAverage(bars, 50))
    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [bars])

  return <div ref={containerRef} className="h-[390px] w-full" aria-label="OHLCV candlestick chart" />
}

