// Capture UTM parameters on landing and keep them for the session (spec §13.2).
const KEY = 'kent-utm'
const PARAMS = [
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_term',
  'utm_content',
  'gclid',
  'fbclid',
]

export function captureUtm(search = window.location.search): void {
  const params = new URLSearchParams(search)
  const found: Record<string, string> = {}
  for (const key of PARAMS) {
    const value = params.get(key)
    if (value) found[key] = value.slice(0, 200)
  }
  if (Object.keys(found).length === 0) return
  try {
    if (!sessionStorage.getItem(KEY)) sessionStorage.setItem(KEY, JSON.stringify(found))
  } catch {
    // storage unavailable (private mode): attribution is best-effort
  }
}

export function getUtm(): Record<string, string> {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) ?? '{}') as Record<string, string>
  } catch {
    return {}
  }
}
