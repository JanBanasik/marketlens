import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/utils/cn"

interface MetricCardProps {
  label: string
  value: string
  detail?: string
  tone?: "positive" | "negative" | "neutral" | "warning"
}

export function MetricCard({ label, value, detail, tone = "neutral" }: MetricCardProps) {
  return (
    <Card className="min-w-0">
      <CardContent className="p-3">
        <p className="truncate text-[10px] font-semibold tracking-[0.12em] text-muted-foreground uppercase">
          {label}
        </p>
        <p
          className={cn("metric-number mt-1 truncate text-lg font-semibold", {
            "text-emerald-400": tone === "positive",
            "text-red-400": tone === "negative",
            "text-amber-400": tone === "warning",
          })}
        >
          {value}
        </p>
        {detail ? <p className="mt-1 truncate text-[10px] text-muted-foreground">{detail}</p> : null}
      </CardContent>
    </Card>
  )
}

