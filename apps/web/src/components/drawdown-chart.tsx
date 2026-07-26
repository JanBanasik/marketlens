import { TimeSeriesChart } from "@/components/time-series-chart"
import type { components } from "@/types/generated"

interface DrawdownChartProps {
  points: components["schemas"]["TimeSeriesPoint"][]
}

export function DrawdownChart({ points }: DrawdownChartProps) {
  return <TimeSeriesChart points={points} color="#ef5b5b" label="Drawdown" />
}

