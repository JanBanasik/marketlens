import { AlertTriangle, RotateCcw } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"

interface ErrorPanelProps {
  title?: string
  error: unknown
  onRetry?: () => void
}

export function ErrorPanel({ title = "Panel unavailable", error, onRetry }: ErrorPanelProps) {
  const message = error instanceof Error ? error.message : "An unexpected error occurred."
  return (
    <Card className="border-red-950/80 bg-red-950/10">
      <CardContent className="flex min-h-32 items-center gap-3">
        <AlertTriangle className="size-5 shrink-0 text-red-400" aria-hidden="true" />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium text-red-300">{title}</p>
          <p className="mt-1 text-xs text-muted-foreground">{message}</p>
        </div>
        {onRetry ? (
          <Button variant="outline" size="sm" onClick={onRetry}>
            <RotateCcw aria-hidden="true" /> Retry
          </Button>
        ) : null}
      </CardContent>
    </Card>
  )
}

