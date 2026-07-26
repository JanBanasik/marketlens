import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"

import type { components } from "@/types/generated"

type Point = components["schemas"]["TimeSeriesPoint"]

interface TimeSeriesChartProps {
  points: Point[]
  color: string
  percent?: boolean
  label: string
}

export function TimeSeriesChart({ points, color, percent = true, label }: TimeSeriesChartProps) {
  const data = points.map((point) => ({
    timestamp: point.timestamp.slice(0, 10),
    value: point.value == null ? null : point.value * (percent ? 100 : 1),
  }))
  return (
    <div className="h-52" aria-label={`${label} chart`}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="rgba(55,65,81,.35)" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="timestamp" hide />
          <YAxis
            width={48}
            tick={{ fill: "#707889", fontSize: 9 }}
            tickFormatter={(value: number) => `${value.toFixed(0)}${percent ? "%" : ""}`}
            domain={["auto", "auto"]}
          />
          <Tooltip
            contentStyle={{ background: "#151820", border: "1px solid #2b303b", fontSize: 11 }}
            formatter={(value) => [
              `${Number(value).toFixed(2)}${percent ? "%" : ""}`,
              label,
            ]}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={1.5}
            dot={false}
            connectNulls
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

