import { TimeSeriesChart } from "@/components/time-series-chart"
import type { components } from "@/types/generated"

interface VolatilityChartProps {
  points: components["schemas"]["TimeSeriesPoint"][]
}

export function VolatilityChart({ points }: VolatilityChartProps) {
  return <TimeSeriesChart points={points} color="#dba94b" label="Annualized volatility" />
}

