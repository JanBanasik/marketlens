import { useContext } from "react"

import { RouterContext, type RouterState } from "@/routing/router-store"

export function useRouter(): RouterState {
  const value = useContext(RouterContext)
  if (!value) throw new Error("useRouter must be used inside RouterProvider")
  return value
}

