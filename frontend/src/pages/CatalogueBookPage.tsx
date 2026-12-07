import { useEffect, useRef } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, ChevronLeft, ChevronRight, Download } from 'lucide-react'
import logoOnDark from '@/assets/brand/kent-logo-on-dark.png'
import logoOnLight from '@/assets/brand/kent-logo-on-light.png'
import { BackButton } from '@/components/layout/BackButton'
import { dirFor } from '@/lib/i18n-config'
import { useCatalogue } from '@/lib/queries'
import type { CataloguePageData, CataloguePayload } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/catalogue.css'

/** The online Kent catalogue: a cover with contents, then one spread per page (Admin → Catalogue). */
export default function CatalogueBookPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data, isLoading, isError, refetch } = useCatalogue()
  const [params, setParams] = useSearchParams()
  const pages = data?.pages ?? []
  const spreads = pages.length + 1 // the cover + contents spread, then one per page
  const requested = Number.parseInt(params.get('page') ?? '1', 10)
  const index = Math.min(Math.max((Number.isFinite(requested) ? requested : 1) - 1, 0), spreads - 1)
  const title = data?.title || tr('كتالوج أطقم كنت', 'The Kent catalogue')

  const go = (next: number) => {
    const target = Math.min(Math.max(next, 0), spreads - 1)
    setParams(target === 0 ? {} : { page: String(target + 1) }, {
      replace: true,
      preventScrollReset: true,
    })
  }
  const goRef = useRef(go)
  goRef.current = go

  // Arrow keys turn the pages in reading direction (left = next in Arabic).
  useEffect(() => {
    if (pages.length === 0) return
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (target?.closest('input, textarea, select, [contenteditable="true"]')) return
      if (event.altKey || event.ctrlKey || event.metaKey) return
      const forward = lang === 'ar' ? 'ArrowLeft' : 'ArrowRight'
      const back = lang === 'ar' ? 'ArrowRight' : 'ArrowLeft'
      if (event.key === forward) goRef.current(index + 1)
      else if (event.key === back) goRef.current(index - 1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [index, lang, pages.length])

  // Swipe on touch screens.
  const swipe = useRef<number | null>(null)
  const Prev = lang === 'ar' ? ChevronRight : ChevronLeft
  const Next = lang === 'ar' ? ChevronLeft : ChevronRight

  return (
    <div className="kc-page container-k">
      <BackButton fallback="" />
      <header className="kc-head">
        <div>
          <p className="kc-eyebrow">{data?.eyebrow || tr('كتالوج كنت', 'KENT CATALOGUE')}</p>
          <h1>{title}</h1>
          <p>{data?.tagline || tr('عالم كنت، بين يديك.', 'The world of Kent, in your hands.')}</p>
        </div>
        {data?.pdf && (
          <div className="kc-head-actions">
            <a className="kc-button kc-button-primary" href={data.pdf} download>
              <Download size={20} strokeWidth={1.5} aria-hidden="true" />
              {data.download_label || tr('تحميل PDF', 'Download PDF')}
            </a>
          </div>
        )}
      </header>

      {isLoading && <div className="kc-stage" style={{ minHeight: 480 }} aria-busy="true" />}

      {isError && (
        <div className="kc-empty" role="status">
          <p>{tr('تعذر تحميل الكتالوج.', 'Unable to load the catalogue.')}</p>
          <button className="kc-button" type="button" onClick={() => void refetch()}>
            {tr('إعادة المحاولة', 'Retry')}
          </button>
        </div>
      )}

      {data && pages.length === 0 && data.pdf && (
        <object className="kc-pdf" data={data.pdf} type="application/pdf" aria-label={title}>
          <div className="kc-empty">
            <p>
              {tr('لا يمكن عرض الملف داخل هذا المتصفح.', 'This browser cannot show the file here.')}
            </p>
            <a
              className="kc-button kc-button-primary"
              href={data.pdf}
              target="_blank"
              rel="noopener"
            >
              {tr('فتح الكتالوج', 'Open the catalogue')}
            </a>
          </div>
        </object>
      )}

      {data && pages.length === 0 && !data.pdf && (
        <div className="kc-empty">
          <p>{tr('الكتالوج قيد الإعداد.', 'The catalogue is being prepared.')}</p>
          <Link className="kc-button" to={lp(lang, '/sets')}>
            {tr('عرض جميع الأطقم', 'View all sets')}
          </Link>
        </div>
      )}

      {data && pages.length > 0 && (
        <section className="kc-viewer" aria-label={title}>
          <div
            className="kc-stage"
            onPointerDown={(e) => {
              if (e.pointerType !== 'mouse') swipe.current = e.clientX
            }}
            onPointerUp={(e) => {
              if (swipe.current === null) return
              const dx = e.clientX - swipe.current
              swipe.current = null
              if (Math.abs(dx) < 50) return
              // In Arabic the next page comes from the left: swipe right to turn forward.
              const forward = lang === 'ar' ? dx > 0 : dx < 0
              go(index + (forward ? 1 : -1))
            }}
            onPointerCancel={() => {
              swipe.current = null
            }}
          >
            {index === 0 ? (
              <CoverSpread data={data} title={title} onOpen={(i) => go(i + 1)} />
            ) : (
              <PageSpread page={pages[index - 1]} number={index} />
            )}
          </div>

          <div className="kc-controls">
            <button
              type="button"
              className="kc-nav"
              onClick={() => go(index - 1)}
              disabled={index === 0}
              aria-label={tr('الصفحة السابقة', 'Previous page')}
            >
              <Prev size={22} strokeWidth={1.5} />
            </button>
            <span className="kc-counter" aria-live="polite">
              {index === 0
                ? tr('الغلاف', 'Cover')
                : tr(`صفحة ${index} من ${pages.length}`, `Page ${index} of ${pages.length}`)}
            </span>
            <button
              type="button"
              className="kc-nav"
              onClick={() => go(index + 1)}
              disabled={index === spreads - 1}
              aria-label={tr('الصفحة التالية', 'Next page')}
            >
              <Next size={22} strokeWidth={1.5} />
            </button>
          </div>

          <nav className="kc-thumbs" aria-label={tr('صفحات الكتالوج', 'Catalogue pages')}>
            <button type="button" aria-current={index === 0} onClick={() => go(0)}>
              <span className="kc-thumb-cover">
                <img src={logoOnDark} alt="" />
              </span>
              {tr('الغلاف', 'Cover')}
            </button>
            {pages.map((page, i) => (
              <button
                type="button"
                key={page.id}
                aria-current={index === i + 1}
                onClick={() => go(i + 1)}
              >
                <img src={page.image?.renditions.card ?? page.image?.src} alt="" loading="lazy" />
                {page.title}
              </button>
            ))}
          </nav>
        </section>
      )}
    </div>
  )
}

function CoverSpread({
  data,
  title,
  onOpen,
}: {
  data: CataloguePayload
  title: string
  onOpen: (page: number) => void
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const cover = data.cover_image
  // Reading order: in Arabic the cover is on the right, the contents on the left.
  const coverLeaf = (
    <div className="kc-leaf kc-cover" key="cover">
      {cover ? (
        <img
          className="kc-cover-photo"
          src={cover.renditions.large ?? cover.src}
          srcSet={cover.srcset || undefined}
          sizes="(max-width: 819px) 100vw, 590px"
          alt={title}
        />
      ) : (
        <>
          <img
            className="kc-cover-logo"
            src={logoOnDark}
            alt={tr('كنت فاين تاتش', 'Kent Fine Touch')}
          />
          <span className="kc-cover-rule" />
          <h2>{title}</h2>
        </>
      )}
    </div>
  )
  const contentsLeaf = (
    <div className="kc-leaf kc-contents" dir={dirFor(lang)} key="contents">
      <h2>{tr('المحتويات', 'Contents')}</h2>
      <ol>
        {data.pages.map((page, i) => (
          <li key={page.id}>
            <button type="button" onClick={() => onOpen(i)}>
              <span>{page.title}</span>
              <span>{i + 1}</span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  )
  return (
    <div className="kc-spread">
      {lang === 'ar' ? [contentsLeaf, coverLeaf] : [coverLeaf, contentsLeaf]}
    </div>
  )
}

function PageSpread({ page, number }: { page: CataloguePageData; number: number }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const dir = dirFor(lang)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const photos = page.photos.filter((p) => p.image)
  const setLink = page.product && (
    <Link className="kc-set-link" to={lp(lang, `/products/${page.product}`)}>
      {tr('تفاصيل الطقم', 'Set details')} <Arrow size={17} />
    </Link>
  )
  return (
    // The open book as in the design: the main photo on the left page, the details on the right.
    <article className="kc-spread" aria-label={page.title}>
      <div className="kc-leaf" dir={dir}>
        <div className="kc-leaf-head">
          <img src={logoOnLight} alt="" />
          <h2>{page.title}</h2>
        </div>
        <div className="kc-main-photo">
          {page.image && (
            <img
              src={page.image.renditions.large ?? page.image.src}
              srcSet={page.image.srcset || undefined}
              sizes="(max-width: 819px) 100vw, 590px"
              alt={page.title}
            />
          )}
        </div>
        <span className="kc-folio">{number * 2}</span>
      </div>
      <div className="kc-leaf" dir={dir}>
        {photos.length > 0 ? (
          <>
            <div className="kc-details" data-count={photos.length}>
              {photos.slice(0, 4).map((photo) => (
                <figure key={photo.id}>
                  <img
                    src={photo.image!.renditions.card ?? photo.image!.src}
                    alt={photo.caption || page.title}
                    loading="lazy"
                  />
                  {photo.caption && <figcaption>{photo.caption}</figcaption>}
                </figure>
              ))}
            </div>
            {(page.subtitle || setLink) && (
              <div className="kc-leaf-foot">
                {page.subtitle && <p>{page.subtitle}</p>}
                {setLink}
              </div>
            )}
          </>
        ) : (
          <div className="kc-solo">
            <h2>{page.title}</h2>
            {page.subtitle && <p>{page.subtitle}</p>}
            {setLink}
          </div>
        )}
        <span className="kc-folio">{number * 2 + 1}</span>
      </div>
    </article>
  )
}
