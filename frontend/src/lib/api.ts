import type { Lang } from './i18n-config'

// No runtime imports here: tests/api.test.mjs loads this file on its own.

export class ApiError extends Error {
  constructor(
    public status: number,
    public body: unknown,
  ) {
    super(`API ${status}`)
  }
}

function apiUrl(path: string, lang?: Lang): URL {
  const url = new URL(`/api/${path.replace(/^\//, '')}`, window.location.origin)
  if (lang) url.searchParams.set('lang', lang)
  return url
}

/** Thin fetch wrapper for the Django REST API (spec Â§11). Paths are relative to /api/. */
export async function apiGet<T>(path: string, lang?: Lang, init?: RequestInit): Promise<T> {
  const url = apiUrl(path, lang)
  const headers = new Headers(init?.headers)
  if (!headers.has('Accept')) headers.set('Accept', 'application/json')
  const res = await fetch(url, {
    ...init,
    headers,
  })
  const body = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, body)
  return body as T
}

/**
 * POST JSON (plain object) or multipart (FormData) to a form endpoint.
 * `lang` selects the language of server-side validation messages.
 */
export async function apiPost<T>(
  path: string,
  data: Record<string, unknown> | FormData,
  lang?: Lang,
  init?: RequestInit,
): Promise<T> {
  const url = apiUrl(path, lang)
  const headers = new Headers(init?.headers)
  if (!headers.has('Accept')) headers.set('Accept', 'application/json')
  const isForm = typeof FormData !== 'undefined' && data instanceof FormData
  if (!isForm) headers.set('Content-Type', 'application/json')
  const res = await fetch(url, {
    ...init,
    method: 'POST',
    headers,
    body: isForm ? (data as FormData) : JSON.stringify(data),
  })
  const body = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, body)
  return body as T
}

/** Field errors from a DRF 400 response: { field: ["message"] } â†’ { field: "message" }. */
export function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || error.status !== 400 || !error.body) return {}
  const out: Record<string, string> = {}
  for (const [field, value] of Object.entries(error.body as Record<string, unknown>)) {
    const first = Array.isArray(value) ? value[0] : value
    if (typeof first === 'string') out[field] = first
  }
  return out
}

/** The server's own message for 403/429 etc., if it sent one. */
export function errorDetail(error: unknown): string | undefined {
  if (!(error instanceof ApiError) || !error.body || typeof error.body !== 'object') return
  const detail = (error.body as { detail?: unknown }).detail
  return typeof detail === 'string' ? detail : undefined
}

/** Keep errors for hidden context fields visible at form level. */
export function formErrorMessage(
  error: unknown,
  renderedFields: readonly string[],
  fallback: string,
): string | undefined {
  const errors = fieldErrors(error)
  const unhandled = Object.entries(errors).find(([field]) => !renderedFields.includes(field))
  if (unhandled) return unhandled[1]
  return errorDetail(error) ?? (Object.keys(errors).length === 0 ? fallback : undefined)
}

