import { useEffect } from 'react'
import { useLocation, useNavigate, useNavigationType } from 'react-router-dom'

/**
 * The visitor's path through the site, one entry per browser-history step, so the on-page
 * “Back” button returns to the page they came from: not the same page with other filters, another
 * `#section`, or the other language.
 *
 * React Router numbers each history entry (`history.state.idx`); the trail stores the pathname at
 * each index in sessionStorage, so it survives a reload, like the history itself.
 */
const TRAIL = 'kent-nav-trail'
const BACK_LANG = 'kent-back-lang'
const LANG_PREFIX = /^\/(ar|en)(?=\/|$)/

function read(): string[] {
  try {
    const value: unknown = JSON.parse(sessionStorage.getItem(TRAIL) ?? '[]')
    return Array.isArray(value) ? value.map(String) : []
  } catch {
    return []
  }
}

function write(trail: string[]) {
  try {
    sessionStorage.setItem(TRAIL, JSON.stringify(trail.slice(-100)))
  } catch {
    /* Optional storage: Back then steps one entry, as before. */
  }
}

function historyIndex(): number {
  const idx: unknown = (window.history.state as { idx?: unknown } | null)?.idx
  return typeof idx === 'number' ? idx : 0
}

/** "/ar/products/x/" → "/products/x": the page, whatever its language. */
export const pageOf = (pathname: string) =>
  pathname.replace(LANG_PREFIX, '').replace(/\/$/, '') || '/'

/** Records each history step. Mount once, in the layout that wraps every page. */
export function useNavTrail() {
  const { pathname, search, hash, key } = useLocation()
  const type = useNavigationType()
  const navigate = useNavigate()

  // Going back, ScrollRestoration puts the page where the visitor left it, but while the page
  // swaps in, the browser's scroll anchoring “corrects” that spot (home landed ~370px lower).
  // Anchoring is paused for that moment only; it still steadies the page as images load later.
  useEffect(() => {
    const scrollers = [document.documentElement, document.body]
    const pause = (value: string) => scrollers.forEach((el) => (el.style.overflowAnchor = value))
    let timer = 0
    const onPop = () => {
      pause('none')
      window.clearTimeout(timer)
      timer = window.setTimeout(() => pause(''), 600)
    }
    window.addEventListener('popstate', onPop)
    return () => {
      window.removeEventListener('popstate', onPop)
      window.clearTimeout(timer)
      pause('')
    }
  }, [])

  useEffect(() => {
    // Back from a page in the other language: show the page we came back to in this one.
    let want: string | null = null
    try {
      want = sessionStorage.getItem(BACK_LANG)
      sessionStorage.removeItem(BACK_LANG)
    } catch {
      /* Optional storage. */
    }
    const lang = LANG_PREFIX.exec(pathname)?.[1]
    if (want && lang && want !== lang) {
      navigate(pathname.replace(LANG_PREFIX, `/${want}`) + search + hash, { replace: true })
      return
    }
    const idx = historyIndex()
    // A new step cuts off the steps that were ahead of it, as the browser does.
    const trail = type === 'PUSH' ? read().slice(0, idx) : read()
    trail[idx] = pathname
    write(trail)
  }, [pathname, search, hash, key, type, navigate])
}

/**
 * How many history steps back the previous page is (a negative number), or null when this
 * visit started here. `lang` is the language the visitor reads now.
 */
export function stepsBack(pathname: string, lang: string): number | null {
  const idx = historyIndex()
  const trail = read()
  const here = pageOf(pathname)
  for (let i = idx - 1; i >= 0; i--) {
    const entry = trail[i]
    // An entry we know nothing about (storage was cleared) is treated as another page.
    if (entry === undefined || pageOf(entry) !== here) {
      if (entry !== undefined && LANG_PREFIX.exec(entry)?.[1] !== lang) {
        try {
          sessionStorage.setItem(BACK_LANG, lang)
        } catch {
          /* Optional storage. */
        }
      }
      return i - idx
    }
  }
  return null
}
