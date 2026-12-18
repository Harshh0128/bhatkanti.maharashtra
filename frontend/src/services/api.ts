const base = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

export type Params = Record<string, string | number | boolean | null | undefined>

export function query(params: Params) {
  const values = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') values.set(key, String(value))
  }
  const search = values.toString()
  return search ? `?${search}` : ''
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

export async function api<T>(path: string, options: { signal?: AbortSignal; method?: string; body?: unknown } = {}): Promise<T> {
  const { signal, method = 'GET', body } = options
  const headers = new Headers()
  const multipart = body instanceof FormData
  if (body !== undefined && !multipart) headers.set('Content-Type', 'application/json')
  if (method !== 'GET') {
    const csrf = document.cookie.split('; ').find((part) => part.startsWith('mahaexplore_csrf_token='))?.split('=')[1]
    if (csrf) headers.set('X-CSRF-Token', csrf)
  }
  const response = await fetch(`${base}${path}`, {
    method, signal, headers, credentials: 'include',
    body: multipart ? body : body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}))
    const message = Array.isArray(detail) ? detail.map((issue) => `${issue.loc?.at(-1)} · ${issue.msg}`).join('\n') : detail
    throw new ApiError(response.status, message || response.statusText)
  }
  return response.json()
}

export function safeUrl(value?: string | null) {
  if (!value) return undefined
  try {
    const url = new URL(value, window.location.origin)
    return ['https:', 'http:'].includes(url.protocol) ? url.href : undefined
  } catch {
    return undefined
  }
}

export function directions(place: { latitude: number; longitude: number }) {
  return `https://www.google.com/maps/dir/?api=1&destination=${place.latitude},${place.longitude}`
}
