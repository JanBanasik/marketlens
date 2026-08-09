import { Activity, BarChart3 } from "lucide-react"
import type { PropsWithChildren } from "react"

import { AppLink } from "@/components/app-link"
import { LiveStreamStatus } from "@/components/live-stream-status"
import { SymbolSearch } from "@/components/symbol-search"
import { Watchlist } from "@/components/watchlist"
import { useRouter } from "@/hooks/use-router"
import { WatchlistProvider } from "@/stores/watchlist-context"
import { LiveStreamProvider } from "@/stores/live-stream-context"
import { cn } from "@/utils/cn"

export function AppShell({ children }: PropsWithChildren) {
  const { pathname, search } = useRouter()
  const securityPath = pathname.startsWith("/security/")
    ? `${pathname}${search}`
    : "/security/AAPL"
  return (
    <WatchlistProvider>
      <LiveStreamProvider>
        <div className="min-h-screen">
          <header className="fixed inset-x-0 top-0 z-40 flex h-12 items-center gap-4 border-b bg-background/95 px-3 backdrop-blur-md">
            <AppLink className="flex shrink-0 items-center gap-2" to="/">
              <span className="flex size-7 items-center justify-center rounded bg-primary text-primary-foreground">
                <Activity className="size-4" aria-hidden="true" />
              </span>
              <span className="hidden text-sm font-semibold tracking-tight sm:inline">MarketLens</span>
            </AppLink>
            <nav className="hidden items-center gap-1 md:flex" aria-label="Primary navigation">
              <AppLink
                to="/"
                className={cn(
                  "rounded px-2 py-1.5 text-[11px] font-medium text-muted-foreground hover:text-foreground",
                  pathname === "/" && "bg-secondary text-foreground",
                )}
              >
                Overview
              </AppLink>
              <AppLink
                to={securityPath}
                className={cn(
                  "rounded px-2 py-1.5 text-[11px] font-medium text-muted-foreground hover:text-foreground",
                  pathname.startsWith("/security/") && "bg-secondary text-foreground",
                )}
              >
                Security
              </AppLink>
            </nav>
            <div className="flex flex-1 justify-center">
              <SymbolSearch />
            </div>
            <div className="flex items-center gap-3 text-[10px] text-muted-foreground">
              <LiveStreamStatus />
              <span className="hidden items-center gap-2 sm:flex">
                <BarChart3 className="size-3" aria-hidden="true" /> Research only
              </span>
            </div>
          </header>
          <div className="flex pt-12">
            <Watchlist />
            <main className="min-w-0 flex-1">{children}</main>
          </div>
        </div>
      </LiveStreamProvider>
    </WatchlistProvider>
  )
}
