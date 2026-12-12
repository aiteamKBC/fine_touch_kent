import { ClipboardList, Menu, Search, ShoppingBag, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation } from 'react-router-dom'
import { cx } from '@/lib/format'
import { lp, useLang } from '@/lib/useLang'
import { cartCount, useCart } from '@/stores/cart'
import { useQuote } from '@/stores/quote'
import { LangSwitch } from './LangSwitch'
import { ThemeToggle } from './ThemeToggle'
import { Wordmark } from './Wordmark'
import { useHomeContent } from '@/lib/homeContent'
import { useProduct } from '@/lib/queries'
import { ReadingToggle } from './ReadingToggle'
import { ViewSwitch } from './ViewSwitch'

/** One word per section; it turns gold and underlined on hover and while that section is open. */
type NavItem = {
  id: string
  label: string
  to: string
  /** Paths (after /ar or /en) that belong to this section; none = the home page only. */
  section?: string[]
}

export function Header({ home = false }: { home?: boolean }) {
  const { block, url } = useHomeContent()
  const { t } = useTranslation()
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const openQuote = useQuote((s) => s.openQuote)
  const defaultItems: NavItem[] = [
    { id: 'home', label: t('nav.home'), to: lp(lang) },
    {
      id: 'sets',
      label: t('nav.sets'),
      to: lp(lang, '/sets'),
      section: ['/sets', '/collections'],
    },
    {
      id: 'pieces',
      label: t('nav.byPiece'),
      to: lp(lang, '/products'),
      section: ['/products'],
    },
    {
      // Jumps to the catalogue section on the home page (KentHomePage, id="home-catalogue").
      id: 'catalogue',
      label: tr('الكتالوج', 'Catalogue'),
      to: lp(lang) + '#home-catalogue',
      section: [],
    },
    // Services stay in the services band, corporate banner and footer (spec §7), not the top nav.
    { id: 'about', label: t('nav.about'), to: lp(lang, '/about'), section: ['/about'] },
    { id: 'contact', label: t('nav.contact'), to: lp(lang, '/contact'), section: ['/contact'] },
  ]
  const count = useCart((s) => cartCount(s.lines))
  const { pathname, search } = useLocation()
  const [menu, setMenu] = useState(false)
  const menuButton = useRef<HTMLButtonElement>(null)
  // Once the page moves, the bar (which follows the visitor on every page) gets a solid
  // background so it stays readable over the content beneath it.
  const [scrolled, setScrolled] = useState(() => typeof window !== 'undefined' && window.scrollY > 8)
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])
  const route = pathname + search
  const [menuPath, setMenuPath] = useState(route)
  if (menuPath !== route) {
    setMenuPath(route)
    setMenu(false)
  }
  useEffect(() => {
    if (!menu) return
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const desktop = window.matchMedia('(min-width: 1280px)')
    const closeOnDesktop = () => {
      if (desktop.matches) setMenu(false)
    }
    desktop.addEventListener('change', closeOnDesktop)
    return () => {
      document.body.style.overflow = previous
      desktop.removeEventListener('change', closeOnDesktop)
    }
  }, [menu])
  useEffect(() => {
    if (!menu) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      setMenu(false)
      menuButton.current?.focus()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [menu])
  // Path without the language prefix, e.g. "/collections/filora".
  const customNav = block('navigation')
  const items: NavItem[] = customNav?.items.length
    ? customNav.items
        .filter((i) => i.visible)
        .map((i) => ({
          id: String(i.id),
          label: i.title,
          to: url(i.url, lp(lang)),
          section: [i.url],
        }))
    : defaultItems
  const current = pathname.replace(/^\/(ar|en)(?=\/|$)/, '') || '/'
  // A full-set detail page lives at /products/{slug}, the same path space as a single piece.
  // We read the current product (shared react-query cache, no extra request) so the bar can tell
  // a set apart: on a set it lights "الأطقم", never "القطع".
  const detailSlug = current.match(/^\/products\/([^/]+)$/)?.[1]
  const { data: detailProduct } = useProduct(detailSlug)
  const onSetDetail = Boolean(detailSlug) && detailProduct?.is_full_set === true
  const inSection = (item: NavItem) => {
    if (onSetDetail && item.section) {
      // The set belongs to the Sets section, not Pieces, though both share /products.
      if (item.section.includes('/sets')) return true
      if (item.section.includes('/products')) return false
    }
    return item.section
      ? item.section.some((path) => current === path || current.startsWith(path + '/'))
      : current === '/'
  }
  function navigation() {
    return items.map((item) => {
      const active = inSection(item)
      return (
        <li key={item.id} className="site-nav-item">
          <Link
            to={item.to}
            className={cx('site-nav-link', active && 'is-active')}
            aria-current={active ? 'true' : undefined}
            onClick={() => setMenu(false)}
          >
            {item.label}
          </Link>
        </li>
      )
    })
  }
  function requestQuote() {
    setMenu(false)
    if (customNav?.button_url) {
      window.location.assign(url(customNav.button_url, lp(lang, '/contact')))
      return
    }
    openQuote({ source: 'header' })
  }
  if (customNav?.visible === false) return null
  return (
    <header
      className={cx(
        'site-header fixed inset-x-0 top-0 z-40',
        home && 'site-header-home',
        menu && 'is-menu-open',
        scrolled && 'is-scrolled',
      )}
    >
      <div className="site-header-inner">
        {customNav?.image ? (
          <Link to={lp(lang)} className="site-header-logo">
            <img src={customNav.image} alt={tr('كنت فاين تاتش', 'Kent Fine Touch')} />
          </Link>
        ) : (
          <Wordmark variant="dark" className="site-header-logo" />
        )}
        <span className="site-header-rule site-brand-rule" aria-hidden="true" />
        <nav aria-label={t('nav.main')} className="site-desktop-nav">
          <ul>{navigation()}</ul>
        </nav>
        <div className="site-header-actions">
          <Link
            to={lp(lang, '/orders')}
            className="site-icon-button site-orders-icon"
            aria-label={tr('طلباتي', 'My orders')}
            title={tr('طلباتي', 'My orders')}
          >
            <ClipboardList size={22} strokeWidth={1.4} aria-hidden="true" />
          </Link>
          <Link
            to={lp(lang, '/cart')}
            className="site-icon-button"
            aria-label={count ? t('nav.cartCount', { count }) : t('nav.cart')}
          >
            <ShoppingBag size={22} strokeWidth={1.4} />
            {count > 0 && (
              <span className="cart-badge num" aria-hidden="true">
                {count}
              </span>
            )}
          </Link>
          <Link
            to={lp(lang, '/products')}
            className="site-icon-button"
            aria-label={t('nav.search')}
          >
            <Search size={23} strokeWidth={1.4} />
          </Link>
          <ThemeToggle className="site-theme-toggle" />
          <LangSwitch className="site-language-switch" />
          <ViewSwitch className="site-view-switch" />
          <span className="site-header-rule site-action-rule" aria-hidden="true" />
          <button
            type="button"
            className="site-quote-btn site-desktop-quote"
            onClick={requestQuote}
          >
            {customNav?.button_text || t('cta.requestQuote')}
          </button>
          <button
            ref={menuButton}
            type="button"
            className="site-icon-button site-menu-toggle"
            aria-expanded={menu}
            aria-controls="mobile-menu"
            aria-label={menu ? t('nav.close') : t('nav.menu')}
            onClick={() => setMenu(!menu)}
          >
            {menu ? <X size={22} strokeWidth={1.4} /> : <Menu size={22} strokeWidth={1.4} />}
          </button>
        </div>
      </div>
      {menu && (
        <div id="mobile-menu" className="site-mobile-menu">
          <nav aria-label={t('nav.main')}>
            <ul>
              {navigation()}
              {/* On the narrowest phones the orders icon leaves the bar for this link. */}
              <li className="site-nav-item site-menu-orders">
                <Link
                  to={lp(lang, '/orders')}
                  className="site-nav-link"
                  onClick={() => setMenu(false)}
                >
                  {tr('طلباتي', 'My orders')}
                </Link>
              </li>
            </ul>
            <ReadingToggle />
            <button type="button" className="site-quote-btn" onClick={requestQuote}>
              {t('cta.requestQuote')}
            </button>
          </nav>
        </div>
      )}
    </header>
  )
}
