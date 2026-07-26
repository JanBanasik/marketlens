import { NotFoundPage } from "@/pages/not-found-page"
import { OverviewPage } from "@/pages/overview-page"
import { SecurityPage } from "@/pages/security-page"
import { useRouter } from "@/hooks/use-router"

export function RouteView() {
  const { pathname } = useRouter()
  if (pathname === "/") return <OverviewPage />
  const match = /^\/security\/([A-Za-z0-9.^=_-]{1,15})$/.exec(pathname)
  if (match?.[1]) return <SecurityPage symbol={decodeURIComponent(match[1]).toUpperCase()} />
  return <NotFoundPage />
}
