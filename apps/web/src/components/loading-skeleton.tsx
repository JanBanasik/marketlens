import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"

interface LoadingSkeletonProps {
  rows?: number
  height?: string
}

export function LoadingSkeleton({ rows = 3, height = "h-56" }: LoadingSkeletonProps) {
  return (
    <Card aria-label="Loading">
      <CardHeader>
        <Skeleton className="h-3 w-32" />
        <Skeleton className="h-5 w-16" />
      </CardHeader>
      <CardContent className={height}>
        <div className="space-y-3">
          {Array.from({ length: rows }, (_, index) => (
            <Skeleton key={`skeleton-${String(index)}`} className="h-6 w-full" />
          ))}
        </div>
      </CardContent>
    </Card>
  )
}

