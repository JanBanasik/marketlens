import {
  AlertTriangle,
  Building2,
  CalendarDays,
  ExternalLink,
  FileText,
  Landmark,
  Newspaper,
} from "lucide-react"
import { useState } from "react"

import { AppLink } from "@/components/app-link"
import { EmptyState } from "@/components/empty-state"
import { Button } from "@/components/ui/button"
import { Card, CardHeader, CardTitle } from "@/components/ui/card"
import type { MarketEvent, MarketEventResponse, MarketEventType } from "@/types/market"
import { cn } from "@/utils/cn"
import { formatDateTime } from "@/utils/format"

type EventFilter = "all" | "news" | "filings" | "macro" | "corporate"

const FILTERS: ReadonlyArray<{
  key: EventFilter
  label: string
  types?: readonly MarketEventType[]
}> = [
  { key: "all", label: "All" },
  { key: "news", label: "News", types: ["news"] },
  { key: "filings", label: "Filings", types: ["filing"] },
  { key: "macro", label: "Macro", types: ["central_bank", "economic_release"] },
  {
    key: "corporate",
    label: "Corporate",
    types: ["earnings", "dividend", "split", "analyst_action", "corporate_action"],
  },
]

const PAGE_SIZE = 8
const HTML_ENTITY_PATTERN = /&(amp|quot|#39|apos|lt|gt);/g
const HTML_ENTITIES: Record<string, string> = {
  "&amp;": "&",
  "&quot;": '"',
  "&#39;": "'",
  "&apos;": "'",
  "&lt;": "<",
  "&gt;": ">",
}

function decodeProviderText(value: string): string {
  return value.replace(HTML_ENTITY_PATTERN, (entity) => HTML_ENTITIES[entity] ?? entity)
}

function matchesFilter(event: MarketEvent, filter: EventFilter): boolean {
  const types = FILTERS.find((item) => item.key === filter)?.types
  return !types || types.some((type) => type === event.event_type)
}

function eventLabel(type: MarketEventType): string {
  return type.replaceAll("_", " ")
}

function EventTypeIcon({ type }: { type: MarketEventType }) {
  if (type === "news") return <Newspaper aria-hidden="true" />
  if (type === "filing") return <FileText aria-hidden="true" />
  if (type === "central_bank" || type === "economic_release") {
    return <Landmark aria-hidden="true" />
  }
  if (type === "earnings" || type === "dividend" || type === "split") {
    return <CalendarDays aria-hidden="true" />
  }
  return <Building2 aria-hidden="true" />
}

function EventRow({ event, activeSymbol }: { event: MarketEvent; activeSymbol?: string }) {
  const primary = event.provenance.quality === "primary_source"
  const simulated = event.provenance.quality === "simulated"
  return (
    <article className="grid gap-3 px-4 py-4 transition-colors hover:bg-accent/25 sm:grid-cols-[145px_minmax(0,1fr)]">
      <div className="font-mono text-[9px] leading-relaxed text-muted-foreground">
        <time dateTime={event.occurred_at}>{formatDateTime(event.occurred_at)}</time>
        <p className="mt-1 capitalize">{event.importance} importance</p>
      </div>
      <div className="min-w-0">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span
            className={cn(
              "inline-flex size-6 items-center justify-center rounded border [&_svg]:size-3.5",
              event.importance === "critical" || event.importance === "high"
                ? "border-amber-900/70 bg-amber-950/40 text-amber-400"
                : "border-border bg-secondary text-muted-foreground",
            )}
          >
            <EventTypeIcon type={event.event_type} />
          </span>
          <span className="font-mono text-[9px] tracking-wider text-foreground uppercase">
            {eventLabel(event.event_type)}
          </span>
          <span className="text-[9px] text-muted-foreground">{event.source_name}</span>
          <span
            className={cn(
              "font-mono text-[8px] tracking-wide uppercase",
              primary ? "text-emerald-400" : simulated ? "text-sky-400" : "text-muted-foreground",
            )}
          >
            {primary ? "Primary source" : simulated ? "Synthetic" : event.provenance.data_kind.replaceAll("_", " ")}
          </span>
        </div>
        <a
          href={event.canonical_url}
          target="_blank"
          rel="noreferrer"
          className="group inline-flex max-w-full items-start gap-2 text-sm leading-snug font-semibold hover:text-primary"
        >
          <span>{decodeProviderText(event.title)}</span>
          <ExternalLink
            className="mt-0.5 size-3 shrink-0 text-muted-foreground group-hover:text-primary"
            aria-hidden="true"
          />
        </a>
        <p className="mt-2 line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">
          {decodeProviderText(event.summary)}
        </p>
        {event.related_symbols && event.related_symbols.length > 0 ? (
          <div className="mt-2 flex flex-wrap gap-x-2 gap-y-1" aria-label="Related instruments">
            {event.related_symbols.slice(0, 6).map((symbol) => (
              <AppLink
                key={symbol}
                to={`/security/${symbol}`}
                className={cn(
                  "font-mono text-[9px] hover:text-primary",
                  symbol === activeSymbol ? "text-primary" : "text-muted-foreground",
                )}
              >
                {symbol}
              </AppLink>
            ))}
            {event.related_symbols.length > 6 ? (
              <span className="font-mono text-[9px] text-muted-foreground">
                +{event.related_symbols.length - 6}
              </span>
            ) : null}
          </div>
        ) : null}
      </div>
    </article>
  )
}

interface MarketEventStreamProps {
  response: MarketEventResponse
  symbol?: string
}

export function MarketEventStream({ response, symbol }: MarketEventStreamProps) {
  const [filter, setFilter] = useState<EventFilter>("all")
  const [visibleCount, setVisibleCount] = useState(PAGE_SIZE)
  const filteredEvents = response.events.filter((event) => matchesFilter(event, filter))
  const visibleEvents = filteredEvents.slice(0, visibleCount)
  const availableSources = response.sources.filter((source) => source.state === "available").length
  const sourceSummary = `${availableSources}/${response.sources.length} sources available`

  const selectFilter = (nextFilter: EventFilter) => {
    setFilter(nextFilter)
    setVisibleCount(PAGE_SIZE)
  }

  return (
    <Card className="scroll-mt-14" aria-labelledby="market-events-heading">
      <CardHeader className="flex-wrap items-start">
        <div>
          <CardTitle id="market-events-heading">Market event stream</CardTitle>
          <p className="mt-1 text-[9px] text-muted-foreground">
            {sourceSummary} · {response.cache.hit ? `cached ${Math.round(response.cache.age_seconds ?? 0)}s` : "fresh response"}
          </p>
        </div>
        <span className="font-mono text-[10px] text-muted-foreground">
          {filteredEvents.length} events
        </span>
      </CardHeader>

      <div className="flex flex-wrap gap-1 border-b px-4 py-2" role="toolbar" aria-label="Filter market events">
        {FILTERS.map((item) => {
          const count = response.events.filter((event) => matchesFilter(event, item.key)).length
          return (
            <Button
              key={item.key}
              size="sm"
              variant={filter === item.key ? "secondary" : "ghost"}
              className="h-7"
              aria-pressed={filter === item.key}
              onClick={() => selectFilter(item.key)}
            >
              {item.label}
              <span className="font-mono text-[9px] text-muted-foreground">{count}</span>
            </Button>
          )
        })}
      </div>

      {response.partial ? (
        <div className="flex items-center gap-2 border-b border-amber-900/50 bg-amber-950/15 px-4 py-2 text-[10px] text-amber-300">
          <AlertTriangle className="size-3.5 shrink-0" aria-hidden="true" />
          Some event sources are unavailable; the timeline is partial.
        </div>
      ) : null}

      {visibleEvents.length > 0 ? (
        <div className="divide-y">
          {visibleEvents.map((event) => (
            <EventRow key={event.id} event={event} activeSymbol={symbol} />
          ))}
        </div>
      ) : (
        <EmptyState
          title="No matching events"
          description={`No ${FILTERS.find((item) => item.key === filter)?.label.toLowerCase() ?? "matching"} events are available from the configured sources.`}
        />
      )}

      {visibleCount < filteredEvents.length ? (
        <div className="border-t p-3 text-center">
          <Button
            variant="outline"
            onClick={() => setVisibleCount((current) => current + PAGE_SIZE)}
          >
            Show more · {filteredEvents.length - visibleCount} remaining
          </Button>
        </div>
      ) : null}
    </Card>
  )
}
