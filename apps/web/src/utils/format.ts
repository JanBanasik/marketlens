export const formatPrice = (value: number, currency = "USD"): string =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: value < 10 ? 4 : 2,
  }).format(value)

export const formatPercent = (value: number | null | undefined, digits = 2): string =>
  value == null ? "—" : `${value >= 0 ? "+" : ""}${value.toFixed(digits)}%`

export const formatCompact = (value: number | null | undefined): string =>
  value == null
    ? "—"
    : new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(
        value,
      )

export const formatDateTime = (value: string): string =>
  new Intl.DateTimeFormat("en-GB", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    timeZoneName: "short",
  }).format(new Date(value))
