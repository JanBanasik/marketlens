import { useCallback, useEffect, useMemo, useState, type PropsWithChildren } from "react"

import { RouterContext } from "@/routing/router-store"

export function RouterProvider({ children }: PropsWithChildren) {
  const [pathname, setPathname] = useState(window.location.pathname)

  useEffect(() => {
    const handlePopState = () => setPathname(window.location.pathname)
    window.addEventListener("popstate", handlePopState)
    return () => window.removeEventListener("popstate", handlePopState)
  }, [])

  const navigate = useCallback((path: string) => {
    if (path === window.location.pathname) return
    window.history.pushState(null, "", path)
    setPathname(path)
    window.scrollTo({ top: 0 })
  }, [])

  const value = useMemo(() => ({ pathname, navigate }), [navigate, pathname])
  return <RouterContext value={value}>{children}</RouterContext>
}

