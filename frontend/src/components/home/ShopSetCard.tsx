import { Info, Palette } from 'lucide-react'
import { Link } from 'react-router-dom'
import { SwatchDot } from '@/components/ui/Swatch'
import type { ProductTile } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'
import { setImage, setTitle } from '@/lib/shop'
import { Availability, Price } from './ShopBits'

/**
 * A set in the home grid (design 21): studio photo, Latin title, price, availability and
 * finishes, then “choose the finish” and “set details”. A sold-out set says so on the photo.
 */
export function ShopSetCard({ product }: { product: ProductTile }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const to = lp(lang, `/products/${product.slug}`)
  const image = setImage(product)
  const inStock = product.in_stock !== false
  const title = setTitle(product, lang)

  return (
    <article className="shop-card">
      <Link to={to} className="shop-card-media" tabIndex={-1} aria-hidden="true">
        {image && (
          <img
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes="(min-width: 1024px) 46vw, 100vw"
            alt=""
            loading="lazy"
          />
        )}
        {!inStock && <span className="shop-badge">{tr('نفد المخزون', 'Sold out')}</span>}
      </Link>
      <div className="shop-card-body">
        <div className="shop-card-row">
          <h3 className="shop-card-title">
            <Link to={to}>
              {title}
              <span className="sr-only"> — {product.name}</span>
            </Link>
          </h3>
          <Price value={product.price} />
        </div>
        <div className="shop-card-row">
          <Availability inStock={inStock} />
          {product.finishes.length > 0 && (
            <ul className="shop-swatches" aria-label={tr('التشطيبات', 'Finishes')}>
              {product.finishes.slice(0, 4).map((f) => (
                <li key={f.slug}>
                  <SwatchDot finish={f} size={20} />
                  <span className="sr-only">{f.name}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div className="shop-card-actions">
          {inStock ? (
            <Link to={to} className="k-btn k-btn-primary">
              <Palette size={17} strokeWidth={1.5} aria-hidden="true" />
              {tr('اختر التشطيب', 'Choose the finish')}
            </Link>
          ) : (
            <span className="k-btn k-btn-disabled" aria-disabled="true">
              {tr('غير متاح', 'Unavailable')}
            </span>
          )}
          <Link to={to} className="k-btn k-btn-outline">
            <Info size={16} strokeWidth={1.5} aria-hidden="true" />
            {tr('تفاصيل الطقم', 'Set details')}
          </Link>
        </div>
      </div>
    </article>
  )
}
