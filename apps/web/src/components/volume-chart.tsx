import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts"

import type { OHLCVBar } from "@/types/market"
import { formatCompact } from "@/utils/format"

interface VolumeChartProps {
  bars: OHLCVBar[]
}

export function VolumeChart({ bars }: VolumeChartProps) {
  const data = bars.map((bar) => ({
    date: bar.timestamp.slice(0, 10),
    volume: bar.volume,
    fill: bar.close >= bar.open ? "#21c47b" : "#ef5b5b",
  }))
  return (
    <div className="h-32" aria-label="Trading volume chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
          <XAxis dataKey="date" hide />
          <YAxis tickFormatter={formatCompact} width={48} tick={{ fill: "#707889", fontSize: 9 }} />
          <Tooltip
            cursor={{ fill: "rgba(100, 116, 139, 0.1)" }}
            contentStyle={{ background: "#151820", border: "1px solid #2b303b", fontSize: 11 }}
            formatter={(value) => [formatCompact(Number(value)), "Volume"]}
          />
          <Bar dataKey="volume" fill="#667085" isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

