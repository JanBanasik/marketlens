import { QueryClient, QueryClientProvider } from "@tanstack/react-query"

import { AppShell } from "@/components/app-shell"
import { RouteView } from "@/components/route-view"
import { RouterProvider } from "@/routing/router-provider"

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: true },
  },
})

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider>
        <AppShell>
          <RouteView />
        </AppShell>
      </RouterProvider>
    </QueryClientProvider>
  )
}
