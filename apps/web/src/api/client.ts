const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ""

export class APIError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code = "request_failed",
  ) {
    super(message)
  }
}

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    signal,
    headers: { Accept: "application/json" },
  })
  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as {
      error?: { code?: string; message?: string }
      detail?: string
    } | null
    throw new APIError(
      payload?.error?.message ?? payload?.detail ?? `Request failed (${response.status})`,
      response.status,
      payload?.error?.code,
    )
  }
  return (await response.json()) as T
}

