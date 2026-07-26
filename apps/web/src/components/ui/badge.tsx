import { cva, type VariantProps } from "class-variance-authority"
import type { HTMLAttributes } from "react"

import { cn } from "@/utils/cn"

const badgeVariants = cva(
  "inline-flex items-center rounded-sm border px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wide",
  {
    variants: {
      variant: {
        neutral: "border-border bg-secondary text-muted-foreground",
        positive: "border-emerald-800/60 bg-emerald-950/60 text-emerald-400",
        negative: "border-red-900/60 bg-red-950/60 text-red-400",
        warning: "border-amber-900/60 bg-amber-950/60 text-amber-400",
        info: "border-sky-900/60 bg-sky-950/60 text-sky-400",
      },
    },
    defaultVariants: { variant: "neutral" },
  },
)

interface BadgeProps extends HTMLAttributes<HTMLSpanElement>, VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />
}

