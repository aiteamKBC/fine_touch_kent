import { Suspense, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Outlet, ScrollRestoration, useParams, useLocation } from 'react-router-dom'
import { CartDrawer } from '@/components/layout/CartDrawer'
import { CartToast } from '@/components/layout/CartToast'
import { CookieNotice } from '@/components/layout/CookieNotice'
import { Footer } from '@/components/layout/Footer'
import { Header } from '@/components/layout/Header'
import { KentAssistant } from '@/components/layout/KentAssistant'
import { WhatsAppFab } from '@/components/layout/WhatsAppFab'
import { QuoteModalHost } from '@/components/product/QuoteModalHost'
import { dirFor, isLang } from '@/lib/i18n-config'
import { useHashScroll } from '@/lib/useHashScroll'
import { useNavTrail } from '@/lib/navTrail'
import NotFoundPage from '@/pages/NotFoundPage'
import { SeoHead } from '@/components/SeoHead'

/** Validates the locale prefix, keeps <html lang dir> and i18next in sync, renders the shell. */
export function LangLayout() {
  useEffect(() => {
    try {
      document.documentElement.classList.toggle(
        'kent-large-reading',
        localStorage.getItem('kent-large-reading') === 'true',
      )
    } catch {
      /* Optional storage. */
    }
  }, [])
  const { lang } = useParams()
  const { pathname } = useLocation()
  const home = pathname.replace(/\/$/, '') === `/${lang}`
  useEffect(() => {
    document.documentElement.classList.toggle('kent-home-route', home)
    return () => document.documentElement.classList.remove('kent-home-route')
  }, [home])
  const { i18n, t } = useTranslation()
  const valid = isLang(lang)
  useHashScroll()
  useNavTrail()

  useEffect(() => {
    if (!valid) return
    document.documentElement.lang = lang
    document.documentElement.dir = dirFor(lang)
    if (i18n.language !== lang) void i18n.changeLanguage(lang)
  }, [lang, valid, i18n])

  if (!valid) return <NotFoundPage />
  // A full-height column: on short pages <main> grows, so the footer always sits at the bottom.
  return (
    <div className="flex min-h-dvh flex-col">
      <SeoHead />
      <a href="#main" className="sr-only-focusable fixed start-4 top-4 z-[60] bg-surface px-4 py-2">
        {t('nav.skip')}
      </a>
      <Header home={home} />
      <main id="main" tabIndex={-1} className="flex-1 outline-none">
        <Suspense fallback={<div className="min-h-screen" aria-busy="true" />}>
          <Outlet />
        </Suspense>
      </main>
      <Footer />
      <div className="floating-contact-actions">
        <WhatsAppFab />
        <KentAssistant />
      </div>
      <CookieNotice />
      <QuoteModalHost />
      <CartDrawer />
      <CartToast />
      <ScrollRestoration getKey={(location) => location.pathname} />
    </div>
  )
}
