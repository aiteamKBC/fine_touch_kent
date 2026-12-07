import { Palette, Search } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { setImage, setTitle } from '@/lib/shop'
import type { ProductTile } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'
import { Availability, Price } from './ShopBits'

/**
 * A set in the home grid (home reference): a wide photo, then the Latin name and price,
 * availability and finishes, and “choose the finish” / “set details”.
 *
 * The whole photo is one link to the set's page, opened at its top: hovering (or focusing) it
 * darkens it with “view the set details”, and a click or tap anywhere on it opens the set.
 * Nothing is fetched on hover; the card never changes height.
 */
export function HomeSetCard({ product }: { product: ProductTile }) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const to = lp(lang, `/products/${product.slug}`)
  const image = setImage(product)
  const title = setTitle(product, lang)
  const inStock = product.in_stock !== false
  const [finish, setFinish] = useState(product.default_finish ?? product.finishes[0]?.slug ?? null)

  const chosen = product.finishes.find((f) => f.slug === finish)
  // The set page opens at its top with this finish already chosen.
  const finishLink = `${to}${chosen ? `?finish=${encodeURIComponent(chosen.slug)}` : ''}`

  return (
    <article className="kh-set">
      <Link
        to={to}
        className="kh-set-media"
        aria-label={tr(`${title}: عرض تفاصيل الطقم`, `${title}: view the set details`)}
      >
        {image && (
          <img
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes="(min-width: 1100px) 430px, (min-width: 640px) 46vw, 92vw"
            alt=""
            loading="lazy"
            width={1000}
            height={400}
          />
        )}
        {!inStock && <span className="kh-soldout">{tr('نفد المخزون', 'Sold out')}</span>}
        <span className="kh-set-reveal" aria-hidden="true">
          <span className="kh-set-reveal-label">
            <Search size={18} strokeWidth={1.5} />
            {tr('عرض تفاصيل الطقم', 'View the set details')}
          </span>
        </span>
      </Link>

      <div className="kh-set-body">
        <div className="kh-set-row">
          <h3 className="kh-set-title">
            <Link to={to} className="kh-latin">
              {title}
            </Link>
            <span className="sr-only"> — {product.name}</span>
          </h3>
          <Price value={product.price} note={false} />
        </div>
        <div className="kh-set-row">
          <Availability inStock={inStock} stockLeft={product.stock_left} />
          {product.finishes.length > 0 && (
            <div
              className="kh-swatches"
              role="group"
              aria-label={tr(`تشطيب ${title}`, `${title} finish`)}
            >
              {product.finishes.slice(0, 4).map((f) => (
                <button
                  key={f.slug}
                  type="button"
                  aria-pressed={finish === f.slug}
                  aria-label={f.name}
                  title={f.name}
                  className="kh-swatch"
                  style={{
                    background: f.swatch_image
                      ? `center / cover url(${f.swatch_image})`
                      : f.swatch_hex,
                  }}
                  onClick={() => setFinish(f.slug)}
                />
              ))}
            </div>
          )}
        </div>
        <div className="kh-set-actions">
          {inStock ? (
            <Link to={finishLink} className="kh-button kh-champagne">
              <Palette size={17} strokeWidth={1.5} aria-hidden="true" />
              {tr('اختر التشطيب', 'Choose the finish')}
            </Link>
          ) : (
            <span className="kh-button kh-disabled" aria-disabled="true">
              {tr('غير متاح', 'Unavailable')}
            </span>
          )}
          <Link to={to} className="kh-button kh-outline">
            {tr('تفاصيل الطقم', 'Set details')}
          </Link>
        </div>
      </div>
    </article>
  )
}
