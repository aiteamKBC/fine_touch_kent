import { ArrowLeft, ArrowRight } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { lp, useLang } from '@/lib/useLang'
import { pageOf, stepsBack } from '@/lib/navTrail'

/** Where Back goes when this visit started on this page (a shared link, a new tab). */
function parentOf(page: string): string {
  if (page === '/checkout') return '/cart'
  if (page.startsWith('/checkout/')) return ''
  const parent = page.replace(/\/[^/]+$/, '')
  return parent === page ? '' : parent
}

/**
 * Returns to the page the visitor came from, with its scroll position, skipping steps that only
 * changed this page (filters, a `#section`, the language). Opened directly, it goes up to the
 * section the page belongs to, e.g. a set → all sets.
 */
export function BackButton({ fallback }: { fallback?: string }) {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const lang = useLang()
  const Arrow = lang === 'ar' ? ArrowRight : ArrowLeft

  function goBack() {
    const steps = stepsBack(pathname, lang)
    if (steps !== null) navigate(steps)
    else navigate(lp(lang, fallback ?? parentOf(pageOf(pathname))), { replace: true })
  }

  return (
    <button type="button" className="page-back-button" onClick={goBack}>
      <Arrow size={18} strokeWidth={1.6} aria-hidden="true" />
      <span>{lang === 'ar' ? 'رجوع' : 'Back'}</span>
    </button>
  )
}
