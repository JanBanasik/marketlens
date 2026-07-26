import { AppLink } from "@/components/app-link"
import { Button } from "@/components/ui/button"

export function NotFoundPage() {
  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center p-6 text-center">
      <p className="font-mono text-sm text-primary">404 / NO DATA</p>
      <h1 className="mt-3 text-2xl font-semibold">Workspace not found</h1>
      <p className="mt-2 text-sm text-muted-foreground">The requested MarketLens route does not exist.</p>
      <AppLink to="/" className="mt-5"><Button>Return to overview</Button></AppLink>
    </div>
  )
}
