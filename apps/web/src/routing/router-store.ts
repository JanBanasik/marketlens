import { createContext } from "react"

export interface RouterState {
  pathname: string
  search: string
  navigate: (path: string) => void
}

export const RouterContext = createContext<RouterState | null>(null)
