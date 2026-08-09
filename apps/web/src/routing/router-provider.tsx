import { useCallback, useEffect, useMemo, useState, type PropsWithChildren } from "react"

import { RouterContext } from "@/routing/router-store"

interface BrowserLocation {
  pathname: string
  search: string
}

const readLocation = (): BrowserLocation => ({
  pathname: window.location.pathname,
  search: window.location.search,
})

export function RouterProvider({ children }: PropsWithChildren) {
  const [location, setLocation] = useState(readLocation)

  useEffect(() => {
    const handlePopState = () => setLocation(readLocation())
    window.addEventListener("popstate", handlePopState)
    return () => window.removeEventListener("popstate", handlePopState)
  }, [])

  const navigate = useCallback((path: string) => {
    const destination = new URL(path, window.location.href)
    const nextLocation = {
      pathname: destination.pathname,
      search: destination.search,
    }
    if (
      nextLocation.pathname === window.location.pathname &&
      nextLocation.search === window.location.search
    ) {
      return
    }
    window.history.pushState(null, "", `${nextLocation.pathname}${nextLocation.search}`)
    setLocation(nextLocation)
    window.scrollTo({ top: 0 })
  }, [])

  const value = useMemo(() => ({ ...location, navigate }), [location, navigate])
  return <RouterContext value={value}>{children}</RouterContext>
}
