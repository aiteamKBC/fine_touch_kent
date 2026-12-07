import { ArrowLeft, ArrowRight, Search } from 'lucide-react'
import { Link } from 'react-router-dom'
import { cx, formatPrice } from '@/lib/format'
import { setTitle } from '@/lib/shop'
import type { ProductTile } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'

function SetImage({ product, sizes }: { product: ProductTile; sizes: string }) {
  const image = product.image
  if (!image) return null
  return (
    <img
      className="set-media-img"
      src={image.renditions.card ?? image.src}
      srcSet={image.srcset || undefined}
      sizes={sizes}
      alt=""
      loading="lazy"
    />
  )
}

/**
 * A full desk set from the sets designs: the product on a warm studio backdrop, the
 * collection name in Latin type, then a short subtitle. The whole photo links to the set's
 * page (opened at its top): hovering or focusing it darkens it with “view the set details”.
 *
 * - `card` (sets page): price line and a filled button.
 * - `compact` (home grid): underlined link.
 * - `feature` (home): wide image beside the copy.
 */
export function SetCard({
  product,
  variant = 'card',
}: {
  product: ProductTile
  variant?: 'card' | 'compact' | 'feature'
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const to = lp(lang, `/products/${product.slug}`)
  const subtitle = product.subtitle || product.name
  const cta = tr('اكتشف الطقم', 'Discover the set')

  return (
    <article className={cx('set-card', `set-card-${variant}`)}>
      <Link
        to={to}
        className="set-media"
        aria-label={tr(
          `${setTitle(product, lang)}: عرض تفاصيل الطقم`,
          `${setTitle(product, lang)}: view the set details`,
        )}
      >
        <SetImage
          product={product}
          sizes={
            variant === 'feature'
              ? '(min-width: 1024px) 60vw, 100vw'
              : '(min-width: 1024px) 30vw, (min-width: 640px) 45vw, 100vw'
          }
        />
        <span className="set-media-reveal" aria-hidden="true">
          <span>
            <Search size={18} strokeWidth={1.5} />
            {tr('عرض تفاصيل الطقم', 'View the set details')}
          </span>
        </span>
      </Link>
      <div className="set-body">
        <h3 className="set-title">
          <Link to={to}>
            {setTitle(product, lang)}
            <span className="sr-only"> — {product.name}</span>
          </Link>
        </h3>
        <p className="set-subtitle">{subtitle}</p>
        {variant === 'card' && (
          <p className="set-price">
            {product.price !== null ? (
              <span className="num">{formatPrice(product.price, lang)}</span>
            ) : (
              tr('السعر عند الطلب', 'Price on request')
            )}
          </p>
        )}
        {variant === 'compact' ? (
          <Link to={to} className="link-underline set-link" tabIndex={-1} aria-hidden="true">
            {cta}
            <Arrow size={15} strokeWidth={1.5} aria-hidden="true" />
          </Link>
        ) : (
          <Link to={to} className="btn btn-primary set-btn" tabIndex={-1} aria-hidden="true">
            {cta}
            <Arrow size={17} strokeWidth={1.5} aria-hidden="true" />
          </Link>
        )}
      </div>
    </article>
  )
}
