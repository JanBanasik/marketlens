import type { InputHTMLAttributes } from "react"

import { cn } from "@/utils/cn"

export function Input({ className, type = "text", ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      type={type}
      className={cn(
        "h-9 w-full rounded-md border border-input bg-background px-3 text-sm outline-none placeholder:text-muted-foreground focus:border-ring disabled:opacity-50",
        className,
      )}
      {...props}
    />
  )
}

