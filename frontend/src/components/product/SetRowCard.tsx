import { ArrowLeft, ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { cx, formatPrice } from '@/lib/format'
import { setTitle } from '@/lib/shop'
import type { ProductTile } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'

/**
 * A desk set on the All sets page (approved design 2026-12-07): the photo beside the name,
 * subtitle, price and “Discover the set”. `wide` lays a lone last card across the whole row.
 * Only the title link takes keyboard focus; the photo and button repeat the same link.
 */
export function SetRowCard({ product, wide = false }: { product: ProductTile; wide?: boolean }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const to = lp(lang, `/products/${product.slug}`)
  const image = product.image ?? product.card_image ?? null
  const title = setTitle(product, lang)

  return (
    <article className={cx('kset-card', wide && 'is-wide')}>
      <Link to={to} className="kset-media" tabIndex={-1} aria-hidden="true">
        {image && (
          <img
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes={wide ? '(min-width: 900px) 260px, 45vw' : '(min-width: 900px) 240px, 45vw'}
            alt=""
            loading="lazy"
          />
        )}
      </Link>
      <div className="kset-body">
        <div className="kset-text">
          <h2 className="kset-title">
            <Link to={to}>
              {title}
              <span className="sr-only"> — {product.name}</span>
            </Link>
          </h2>
          <p className="kset-subtitle">{product.subtitle || product.name}</p>
        </div>
        <p className="kset-price">
          {product.price !== null ? (
            <span className="num">{formatPrice(product.price, lang)}</span>
          ) : (
            tr('السعر عند الطلب', 'Price on request')
          )}
        </p>
        <Link to={to} className="kset-btn" tabIndex={-1} aria-hidden="true">
          {tr('اكتشف الطقم', 'Discover the set')}
          <Arrow size={18} strokeWidth={1.5} aria-hidden="true" />
        </Link>
      </div>
    </article>
  )
}
