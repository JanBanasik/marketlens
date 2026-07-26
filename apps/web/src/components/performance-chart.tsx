import { TimeSeriesChart } from "@/components/time-series-chart"
import type { components } from "@/types/generated"

interface PerformanceChartProps {
  points: components["schemas"]["TimeSeriesPoint"][]
}

export function PerformanceChart({ points }: PerformanceChartProps) {
  return <TimeSeriesChart points={points} color="#45a3ff" label="Relative return" />
}

