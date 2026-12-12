import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Check,
  ChevronLeft,
  ChevronRight,
  Download,
  ZoomIn,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { BackButton } from '@/components/layout/BackButton'
import { Price } from '@/components/home/ShopBits'
import { cx, formatNumber } from '@/lib/format'
import { useCatalogue, useProduct, useProducts } from '@/lib/queries'
import { SETS_TYPE } from '@/lib/sets'
import { collectionTitle, setImage, setTitle } from '@/lib/shop'
import type { Lang } from '@/lib/i18n-config'
import type { Finish, ProductTile } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/catalogue.css'

/**
 * Collections that are three finishes of one family, so the catalogue shows them under a single
 * tab (تراست) with a finish switch, the way the house presents them. A collection not listed here
 * becomes its own family automatically, so adding a set never breaks the page.
 */
const FAMILY_GROUPS: Record<string, string[]> = {
  trust: ['trust', 'silver', 'trust-black'],
}

type Family = { key: string; label: string; latin: string; members: ProductTile[] }

function buildFamilies(sets: ProductTile[]): Family[] {
  const toKey = new Map<string, string>()
  for (const [key, colls] of Object.entries(FAMILY_GROUPS))
    for (const c of colls) toKey.set(c, key)
  const order: string[] = []
  const byKey = new Map<string, ProductTile[]>()
  for (const set of sets) {
    const key = toKey.get(set.collection.slug) ?? set.collection.slug
    if (!byKey.has(key)) {
      byKey.set(key, [])
      order.push(key)
    }
    byKey.get(key)!.push(set)
  }
  return order.map((key) => {
    const members = byKey.get(key)!
    // Order a grouped family by the group list so the finishes read in a fixed order.
    const group = FAMILY_GROUPS[key]
    if (group) {
      members.sort((a, b) => group.indexOf(a.collection.slug) - group.indexOf(b.collection.slug))
    }
    // The family's name comes from the member whose collection is the family key, else the first.
    const lead = members.find((m) => m.collection.slug === key) ?? members[0]
    return { key, label: lead.collection.name, latin: lead.collection.latin_name, members }
  })
}

/** A short finish label for the chips: «زيتي + أسود» → «زيتي», «أسود لامع» → «أسود». */
function finishLabel(finish: Finish): string {
  return (
    finish.name
      .replace(/\s*\+\s*أسود\s*/u, '')
      .replace(/\s*لامع[ةه]?\s*/u, '')
      .trim() || finish.name
  )
}

/** The online Kent catalogue: pick a collection and finish, then explore the set and its pieces. */
export default function CatalogueBookPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data: info } = useCatalogue()
  const sets = useProducts({ type: SETS_TYPE, sort: 'position', pageSize: 48 })
  const results = useMemo(() => sets.data?.results ?? [], [sets.data])
  const families = useMemo(() => buildFamilies(results), [results])
  // Every set in catalogue order, finishes of one family kept together — the stepper walks this.
  const ordered = useMemo(() => families.flatMap((f) => f.members), [families])

  const [selectedSlug, setSelectedSlug] = useState<string | null>(null)
  const current = ordered.find((s) => s.slug === selectedSlug) ?? ordered[0] ?? null
  const family = families.find((f) => f.members.some((m) => m.slug === current?.slug)) ?? null
  const index = ordered.findIndex((s) => s.slug === current?.slug)

  const detail = useProduct(current?.slug)
  const components = detail.data?.components ?? []
  const [shownPiece, setShownPiece] = useState<number | null>(null)
  // Reset the shown piece whenever the chosen set changes.
  useEffect(() => setShownPiece(null), [current?.slug])

  /* ---- slide transition ---- */
  const slideRef = useRef<HTMLDivElement>(null)
  const viewportRef = useRef<HTMLDivElement>(null)
  const slidingRef = useRef(false)
  const reducedMotion = useRef(
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
  const navRef = useRef({ index, ordered, lang })
  navRef.current = { index, ordered, lang }

  const slideTo = useCallback((targetIndex: number) => {
    const { index: idx, ordered: ord, lang: l } = navRef.current
    if (slidingRef.current) return
    const target = ord[targetIndex]
    if (!target || target.slug === ord[idx]?.slug) return

    if (reducedMotion.current || !slideRef.current) {
      setSelectedSlug(target.slug)
      return
    }

    const el = slideRef.current
    const goingNext = targetIndex > idx
    const rtlFactor = l === 'ar' ? -1 : 1
    const exitX = (goingNext ? -1 : 1) * rtlFactor * 55

    slidingRef.current = true
    el.style.transition = 'transform 230ms ease, opacity 170ms ease'
    el.style.transform = `translateX(${exitX}%)`
    el.style.opacity = '0'

    setTimeout(() => {
      setSelectedSlug(target.slug)
      el.style.transition = 'none'
      el.style.transform = `translateX(${-exitX}%)`

      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          el.style.transition = 'transform 230ms ease, opacity 170ms ease'
          el.style.transform = ''
          el.style.opacity = ''
          setTimeout(() => {
            el.style.transition = ''
            slidingRef.current = false
          }, 250)
        })
      })
    }, 250)
  }, [])

  const slideToRef = useRef(slideTo)
  slideToRef.current = slideTo

  /* ---- touch & mouse swipe ---- */
  useEffect(() => {
    const vp = viewportRef.current
    if (!vp) return
    let drag: { x: number; y: number; decided: boolean; horizontal: boolean } | null = null

    function onTouchStart(e: TouchEvent) {
      if (slidingRef.current) return
      if ((e.target as HTMLElement).closest('button, a, input, select, textarea')) return
      const t = e.touches[0]
      drag = { x: t.clientX, y: t.clientY, decided: false, horizontal: false }
    }
    function onTouchMove(e: TouchEvent) {
      if (!drag) return
      const t = e.touches[0]
      const dx = t.clientX - drag.x
      const dy = t.clientY - drag.y
      if (!drag.decided && (Math.abs(dx) > 12 || Math.abs(dy) > 12)) {
        drag.decided = true
        drag.horizontal = Math.abs(dx) > Math.abs(dy) * 1.2
      }
      if (drag.decided && drag.horizontal) e.preventDefault()
      if (drag.decided && !drag.horizontal) drag = null
    }
    function onTouchEnd(e: TouchEvent) {
      const d = drag
      drag = null
      if (!d || !d.horizontal) return
      const t = e.changedTouches[0]
      const dx = t.clientX - d.x
      if (Math.abs(dx) < 40) return
      const { index: idx, ordered: ord, lang: l } = navRef.current
      const isNext = l === 'ar' ? dx > 0 : dx < 0
      if (isNext && idx < ord.length - 1) slideToRef.current(idx + 1)
      else if (!isNext && idx > 0) slideToRef.current(idx - 1)
    }

    function onMouseDown(e: MouseEvent) {
      if (e.button !== 0 || slidingRef.current) return
      if ((e.target as HTMLElement).closest('button, a, input, select, textarea')) return
      drag = { x: e.clientX, y: e.clientY, decided: false, horizontal: false }
      e.preventDefault()
    }
    function onMouseMove(e: MouseEvent) {
      if (!drag) return
      if (!drag.decided && Math.abs(e.clientX - drag.x) > 15) {
        drag.decided = true
        drag.horizontal = true
      }
    }
    function onMouseUp(e: MouseEvent) {
      const d = drag
      drag = null
      if (!d || !d.horizontal) return
      const dx = e.clientX - d.x
      if (Math.abs(dx) < 40) return
      const { index: idx, ordered: ord, lang: l } = navRef.current
      const isNext = l === 'ar' ? dx > 0 : dx < 0
      if (isNext && idx < ord.length - 1) slideToRef.current(idx + 1)
      else if (!isNext && idx > 0) slideToRef.current(idx - 1)
    }

    vp.addEventListener('touchstart', onTouchStart, { passive: true })
    vp.addEventListener('touchmove', onTouchMove, { passive: false })
    vp.addEventListener('touchend', onTouchEnd, { passive: true })
    vp.addEventListener('mousedown', onMouseDown)
    window.addEventListener('mousemove', onMouseMove)
    window.addEventListener('mouseup', onMouseUp)

    return () => {
      vp.removeEventListener('touchstart', onTouchStart)
      vp.removeEventListener('touchmove', onTouchMove)
      vp.removeEventListener('touchend', onTouchEnd)
      vp.removeEventListener('mousedown', onMouseDown)
      window.removeEventListener('mousemove', onMouseMove)
      window.removeEventListener('mouseup', onMouseUp)
    }
  }, [])

  /* ---- keyboard arrows ---- */
  const onStageKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return
    if (e.target instanceof HTMLSelectElement) return
    const { index: idx, ordered: ord, lang: l } = navRef.current
    if (e.key === 'ArrowLeft') {
      e.preventDefault()
      const ni = l === 'ar' ? idx + 1 : idx - 1
      if (ni >= 0 && ni < ord.length) slideToRef.current(ni)
    } else if (e.key === 'ArrowRight') {
      e.preventDefault()
      const ni = l === 'ar' ? idx - 1 : idx + 1
      if (ni >= 0 && ni < ord.length) slideToRef.current(ni)
    }
  }, [])

  const title = info?.title || tr('كتالوج أطقم كنت', 'The Kent catalogue')
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const StepPrev = lang === 'ar' ? ChevronRight : ChevronLeft
  const StepNext = lang === 'ar' ? ChevronLeft : ChevronRight

  const name = current ? setTitle(current, lang) : ''
  const shown = shownPiece !== null ? components[shownPiece] : undefined
  const heroImage = shown?.image ?? (current ? setImage(current) : null)

  const pickFamily = (f: Family) => setSelectedSlug(f.members[0].slug)

  return (
    <div className="kcat container-k">
      <div className="kcat-top">
        <BackButton fallback="/sets" />
        <nav className="kcat-crumb" aria-label={tr('مسار التصفح', 'Breadcrumb')}>
          <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
          <Arrow size={14} strokeWidth={1.6} aria-hidden="true" />
          <span aria-current="page">{tr('الكتالوج', 'Catalogue')}</span>
        </nav>
      </div>

      <header className="kcat-head">
        <div className="kcat-head-text">
          <h1>{title}</h1>
          <p>
            {info?.tagline ||
              tr('اكتشف المجموعة، ثم تفاصيل كل قطعة.', 'Discover the collection, then every piece.')}
          </p>
        </div>
        {info?.pdf && (
          <a className="kcat-pdf" href={info.pdf} download>
            <Download size={18} strokeWidth={1.6} aria-hidden="true" />
            {info.download_label || tr('تحميل PDF', 'Download PDF')}
          </a>
        )}
      </header>

      {sets.isError ? (
        <div className="kcat-note" role="status">
          <p>{tr('تعذّر تحميل الكتالوج.', 'The catalogue could not be loaded.')}</p>
          <button className="kcat-link-btn" type="button" onClick={() => void sets.refetch()}>
            {tr('إعادة المحاولة', 'Try again')}
          </button>
        </div>
      ) : results.length === 0 && sets.data ? (
        <div className="kcat-note">
          <p>{tr('الكتالوج قيد الإعداد.', 'The catalogue is being prepared.')}</p>
          <Link className="kcat-link-btn" to={lp(lang, '/sets')}>
            {tr('عرض جميع الأطقم', 'View all sets')}
          </Link>
        </div>
      ) : (
        <>
          {/* Collection + finish selectors */}
          <div className="kcat-selectors">
            <div className="kcat-select-row">
              <span className="kcat-select-label">{tr('المجموعة:', 'Collection:')}</span>
              <div className="kcat-tabs" role="tablist" aria-label={tr('المجموعة', 'Collection')}>
                {families.map((f) => (
                  <button
                    key={f.key}
                    type="button"
                    role="tab"
                    aria-selected={f.key === family?.key}
                    className={cx('kcat-tab', f.key === family?.key && 'is-active')}
                    onClick={() => pickFamily(f)}
                  >
                    {lang === 'en' ? f.latin || f.label : f.label}
                  </button>
                ))}
              </div>
            </div>

            {family && (
              <div className="kcat-select-row">
                <span className="kcat-select-label">{tr('التشطيب:', 'Finish:')}</span>
                <div
                  className="kcat-finishes"
                  role="radiogroup"
                  aria-label={tr('التشطيب', 'Finish')}
                >
                  {family.members.map((m) => {
                    const f = m.finishes[0]
                    const active = m.slug === current?.slug
                    return (
                      <button
                        key={m.slug}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        className={cx('kcat-finish', active && 'is-active')}
                        onClick={() => setSelectedSlug(m.slug)}
                      >
                        <span
                          className="kcat-finish-dot"
                          style={
                            f
                              ? {
                                  background: f.swatch_image
                                    ? `center/cover url(${f.swatch_image})`
                                    : `linear-gradient(135deg, ${f.swatch_hex} 0 55%, color-mix(in srgb, ${f.swatch_hex} 60%, #000) 55%)`,
                                }
                              : undefined
                          }
                        >
                          {active && <Check size={12} strokeWidth={2.6} aria-hidden="true" />}
                        </span>
                        {f ? finishLabel(f) : m.collection.name}
                      </button>
                    )
                  })}
                </div>
              </div>
            )}
          </div>

          {/* The stage: pieces on one side, the chosen set on the other */}
          <div className="kcat-stage">
            <div className="kcat-stage-viewport" ref={viewportRef} tabIndex={0} onKeyDown={onStageKeyDown}>
            <div className="kcat-stage-slide" ref={slideRef}>
            <section className="kcat-preview" aria-live="polite">
              <p className="kcat-preview-eyebrow">
                {current && tr(`مجموعة ${collectionTitle(current.collection, lang)}`, `${collectionTitle(current.collection, lang)} collection`)}
              </p>
              <h2 className="kcat-preview-title">{tr(`طقم ${name}`, `The ${name} set`)}</h2>
              <p className="kcat-preview-line">
                {(current?.subtitle) || tr('طقم مكتبي متكامل', 'A complete desk set')}
              </p>

              <figure className="kcat-hero">
                {heroImage ? (
                  <img
                    key={heroImage.src}
                    src={heroImage.renditions.large ?? heroImage.renditions.card ?? heroImage.src}
                    srcSet={heroImage.srcset || undefined}
                    sizes="(max-width: 900px) 100vw, 46vw"
                    alt={shown ? shown.name : tr(`طقم ${name}`, `${name} set`)}
                  />
                ) : (
                  <span className="kcat-hero-ph" aria-hidden="true" />
                )}
              </figure>

              {shown ? (
                <div className="kcat-shown">
                  <div>
                    <strong>{shown.name}</strong>
                    {shown.dimensions && <span className="num"> · {shown.dimensions}</span>}
                  </div>
                  <button type="button" className="kcat-shown-reset" onClick={() => setShownPiece(null)}>
                    {tr('عرض الطقم كامل', 'Show the full set')}
                  </button>
                </div>
              ) : (
                <div className="kcat-preview-meta">
                  {current?.piece_count != null && current.piece_count > 0 && (
                    <span className="kcat-preview-count">
                      {tr(`${formatNumber(current.piece_count, lang)} قطعة`, `${current.piece_count} pieces`)}
                    </span>
                  )}
                  <i aria-hidden="true" />
                  {current?.price != null ? (
                    <Price value={current.price} note={false} className="is-large" />
                  ) : (
                    <span className="kcat-preview-quote">{tr('السعر عند الطلب', 'Price on request')}</span>
                  )}
                </div>
              )}

              {current && (
                <Link className="kcat-preview-cta" to={lp(lang, `/products/${current.slug}`)}>
                  {tr('تفاصيل الطقم', 'See the full set')}
                </Link>
              )}
              <p className="kcat-preview-hint">
                {tr(
                  'تصفح التشطيبات واختر ما يناسب مكتبك.',
                  'Browse the finishes and choose what suits your desk.',
                )}
              </p>
            </section>

            <div className="kcat-divider" aria-hidden="true" />

            <section className="kcat-pieces" aria-label={tr('مكوّنات الطقم', 'The set’s pieces')}>
              <div className="kcat-pieces-head">
                <h3>{tr('مكوّنات الطقم', 'The set’s pieces')}</h3>
                <p>{tr('اضغط على القطعة لعرض التفاصيل', 'Tap a piece to see its details')}</p>
              </div>
              <div className="kcat-piece-grid">
                {detail.isLoading &&
                  [0, 1, 2, 3, 4, 5].map((i) => (
                    <span key={i} className="kcat-piece is-loading" aria-hidden="true" />
                  ))}
                {components.map((c, i) => (
                  <button
                    key={`${c.slug}-${i}`}
                    type="button"
                    className={cx('kcat-piece', shownPiece === i && 'is-shown')}
                    aria-pressed={shownPiece === i}
                    onClick={() => setShownPiece(shownPiece === i ? null : i)}
                  >
                    <span className="kcat-piece-media">
                      {c.image ? (
                        <img
                          src={c.image.renditions.card ?? c.image.src}
                          srcSet={c.image.srcset || undefined}
                          sizes="150px"
                          alt=""
                          loading="lazy"
                        />
                      ) : null}
                      <span className="kcat-piece-zoom" aria-hidden="true">
                        <ZoomIn size={14} strokeWidth={1.8} />
                      </span>
                    </span>
                    <span className="kcat-piece-name">{c.name}</span>
                  </button>
                ))}
              </div>
            </section>
            </div>
            </div>
            {ordered.length > 1 && (
              <nav className="kcat-pager" aria-label={tr('تصفّح الأطقم', 'Browse the sets')}>
                <button
                  type="button"
                  className="kcat-pager-nav"
                  disabled={index <= 0}
                  onClick={() => slideTo(index - 1)}
                  aria-label={tr('الطقم السابق', 'Previous set')}
                >
                  <StepPrev size={20} strokeWidth={1.8} aria-hidden="true" />
                </button>
                <span className="kcat-pager-count" aria-live="polite">
                  {tr(
                    `الطقم ${formatNumber(index + 1, lang)} من ${formatNumber(ordered.length, lang)}`,
                    `Set ${index + 1} of ${ordered.length}`,
                  )}
                </span>
                <button
                  type="button"
                  className="kcat-pager-nav"
                  disabled={index >= ordered.length - 1}
                  onClick={() => slideTo(index + 1)}
                  aria-label={tr('الطقم التالي', 'Next set')}
                >
                  <StepNext size={20} strokeWidth={1.8} aria-hidden="true" />
                </button>
              </nav>
            )}
          </div>
        </>
      )}

      <div className="kcat-foot">
        <Link className="kcat-foot-link" to={lp(lang, '/sets')}>
          <Arrow size={16} strokeWidth={1.7} aria-hidden="true" />
          {tr('عرض جميع الأطقم', 'View all sets')}
        </Link>
      </div>
    </div>
  )
}
