import { CircleX } from 'lucide-react'
import type { ReactNode } from 'react'
import { cx, formatPrice } from '@/lib/format'
import { useLang } from '@/lib/useLang'
import { useDemoLabels } from '@/stores/preview'

/** “● متاح” / “⊗ غير متاح” pill from the designs. */
export function Availability({
  inStock,
  className,
  stockLeft,
}: {
  inStock: boolean
  className?: string
  stockLeft?: number | null
}) {
  const lang = useLang()
  return (
    <span className={cx('k-avail', !inStock && 'is-out', className)}>
      {inStock ? (
        <i className="k-avail-dot" aria-hidden="true" />
      ) : (
        <CircleX size={14} strokeWidth={1.6} aria-hidden="true" />
      )}
      {inStock
        ? stockLeft != null && stockLeft > 0 && stockLeft <= 3
          ? lang === 'ar'
            ? `متبقي ${stockLeft} فقط`
            : `Only ${stockLeft} left`
          : lang === 'ar'
            ? 'متاح'
            : 'Available'
        : lang === 'ar'
          ? 'غير متاح'
          : 'Unavailable'}
    </span>
  )
}

/** Price in the designs' figure style, with the “trial price” note while in preview mode. */
export function Price({
  value,
  className,
  note = true,
}: {
  value: number | null
  className?: string
  note?: boolean
}) {
  const lang = useLang()
  const demo = useDemoLabels()
  return (
    <span className={cx('k-price', className)}>
      {value !== null ? (
        <strong className="num">{formatPrice(value, lang)}</strong>
      ) : (
        <strong className="k-price-ask">
          {lang === 'ar' ? 'السعر عند الطلب' : 'Price on request'}
        </strong>
      )}
      {note && demo && value !== null && (
        <small>{lang === 'ar' ? 'السعر التجريبي' : 'Trial price'}</small>
      )}
    </span>
  )
}

/** Centred title between two gold hairlines, with an optional line under it. */
export function RuleTitle({
  id,
  children,
  sub,
  as: Tag = 'h2',
}: {
  id?: string
  children: ReactNode
  sub?: ReactNode
  as?: 'h1' | 'h2'
}) {
  return (
    <header className="k-rule-title">
      <div>
        <span aria-hidden="true" />
        <Tag id={id}>{children}</Tag>
        <span aria-hidden="true" />
      </div>
      {sub && <p>{sub}</p>}
    </header>
  )
}
