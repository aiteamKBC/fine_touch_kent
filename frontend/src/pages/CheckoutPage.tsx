import { BackButton } from '@/components/layout/BackButton'
import { CancelPolicy } from '@/components/order/CancelPolicy'
import { Select } from '@/components/ui/Select'
import { useMutation, useQuery } from '@tanstack/react-query'
import {
  Banknote,
  Check,
  ClipboardList,
  CreditCard,
  Info,
  MapPin,
  ShoppingCart,
  Truck,
  UserRound,
  Wallet,
} from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { apiGet, apiPost, ApiError, errorDetail, fieldErrors } from '@/lib/api'
import { cx, formatPrice } from '@/lib/format'
import { lp, useLang } from '@/lib/useLang'
import { designSummary } from '@/lib/nameplate'
import { getUtm } from '@/lib/utm'
import { useSettings } from '@/lib/queries'
import { cartSubtotal, useCart } from '@/stores/cart'
import { useMyOrders } from '@/stores/orders'

type Zone = { id: number; governorate: string; fee_egp: string }
type OrderCreated = {
  total: string
  created_at: string
  reference: string
  payment_method: 'COD' | 'PAYMOB'
  token: string
  checkout_url: string | null
}

/** Item errors come back keyed by line index: {"items": {"1": {"product": ["…"]}}}. */
function itemMessages(value: unknown): string[] {
  if (typeof value === 'string') return [value]
  if (Array.isArray(value)) return value.flatMap(itemMessages)
  if (value && typeof value === 'object') return Object.values(value).flatMap(itemMessages)
  return []
}

/** Guest checkout, Egypt only (spec §9.9). The server recalculates every price and fee. */
export default function CheckoutPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const navigate = useNavigate()
  const lines = useCart((s) => s.lines)
  const { data: settings } = useSettings()
  const [zoneId, setZoneId] = useState('')
  const [method, setMethod] = useState<'COD' | 'PAYMOB'>('COD')
  const zones = useQuery({
    queryKey: ['shipping-zones', lang],
    queryFn: () => apiGet<Zone[]>('shipping-zones/', lang),
  })
  const mutation = useMutation({
    mutationFn: (data: Record<string, unknown>) => apiPost<OrderCreated>('orders/', data, lang),
    onSuccess: (order) => {
      useMyOrders.getState().remember({
        reference: order.reference,
        token: order.token,
        total: order.total,
        createdAt: order.created_at,
      })
      useCart.getState().clear()
      if (order.checkout_url) {
        window.location.assign(order.checkout_url)
        return
      }
      navigate(
        lp(
          lang,
          `/checkout/result?ref=${encodeURIComponent(order.reference)}&token=${encodeURIComponent(order.token)}`,
        ),
        { replace: true },
      )
    },
  })

  if (lines.length === 0 && !mutation.isSuccess) return <Navigate to={lp(lang, '/cart')} replace />

  const errors = fieldErrors(mutation.error)
  const body =
    mutation.error instanceof ApiError
      ? (mutation.error.body as Record<string, unknown> | null)
      : null
  const itemErrors = body?.items ? itemMessages(body.items) : []
  const subtotal = cartSubtotal(lines)
  const zone = zones.data?.find((z) => String(z.id) === zoneId)
  const threshold = settings?.site.free_shipping_threshold ?? 0
  const fee = zone ? (threshold > 0 && subtotal >= threshold ? 0 : Number(zone.fee_egp)) : null
  const price = (v: number) => <span className="num">{formatPrice(v, lang)}</span>

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const value = (key: string) => String(form.get(key) ?? '').trim()
    mutation.mutate({
      name: value('name'),
      phone: value('phone'),
      email: value('email'),
      governorate: Number(zoneId) || null,
      city: value('city'),
      address_line1: value('address_line1'),
      address_line2: value('address_line2'),
      notes: value('notes'),
      payment_method: method,
      items: lines.map((l) => ({
        product: l.slug,
        finish: l.finish?.slug ?? null,
        qty: l.qty,
        personalization: l.personalization,
      })),
      utm: getUtm(),
      website: value('website'),
    })
  }

  const field = (
    name: string,
    label: string,
    props: Record<string, unknown> = {},
    optional = false,
  ) => (
    <label className={cx('checkout-field', props.full ? 'full' : '')}>
      <span>
        {label}
        {optional ? <em> ({tr('اختياري', 'optional')})</em> : <b aria-hidden="true"> *</b>}
      </span>
      <input
        name={name}
        className="field"
        required={!optional}
        aria-invalid={errors[name] ? true : undefined}
        {...Object.fromEntries(Object.entries(props).filter(([k]) => k !== 'full'))}
      />
      {errors[name] && <small className="text-danger">{errors[name]}</small>}
    </label>
  )

  return (
    <div className="checkout-reference">
      <header className="checkout-hero">
        <img src={settings?.media_slots.HERO_MAIN?.src ?? '/images/ref/hero-dark.webp'} alt="" />
        <div className="container-k">
          <span />
          <h1>{tr('إتمام الطلب', 'Complete your order')}</h1>
          <p>
            {tr('أكمل بيانات طلبك لإتمام الشراء.', 'Enter your details to complete your purchase.')}
          </p>
        </div>
      </header>
      <div className="container-k checkout-content">
        <BackButton />
        <ol className="checkout-progress">
          <li>
            <Link to={lp(lang, '/cart')}>
              <ShoppingCart />
              <span>{tr('السلة', 'Cart')}</span>
            </Link>
          </li>
          <li aria-current="step">
            <ClipboardList />
            <span>{tr('بيانات الطلب', 'Order details')}</span>
          </li>
          <li>
            <Check />
            <span>{tr('التأكيد', 'Confirmation')}</span>
          </li>
        </ol>
        <p className="checkout-banner">
          <Info size={18} strokeWidth={1.4} aria-hidden="true" />
          {tr(
            'الشراء المباشر متاح داخل مصر حاليًا — اطلبوا عرض سعر للتوصيل إلى دول الخليج.',
            'Direct purchase is currently available in Egypt; please request a quote for GCC delivery.',
          )}
        </p>
        <form className="cart-layout" onSubmit={submit} noValidate={false}>
          <div className="checkout-steps">
            <div className="checkout-guest">
              <UserRound size={22} />
              <strong>{tr('الشراء كضيف', 'Guest checkout')}</strong>
              <small>
                {tr('أكمل طلبك دون إنشاء حساب', 'Complete your order without creating an account')}
              </small>
            </div>
            <section className="checkout-card">
              <h2 className="form-section-title">
                <UserRound size={27} />
                {tr('بيانات التواصل', 'Contact details')}
              </h2>
              <div className="checkout-grid">
                {field('name', tr('الاسم الكامل', 'Full name'), {
                  autoComplete: 'name',
                  maxLength: 120,
                  full: true,
                })}
                {field('phone', tr('رقم الموبايل', 'Mobile number'), {
                  type: 'tel',
                  dir: 'ltr',
                  autoComplete: 'tel',
                  placeholder: '+20 1xx xxx xxxx',
                })}
                {field(
                  'email',
                  tr('البريد الإلكتروني', 'Email'),
                  {
                    type: 'email',
                    dir: 'ltr',
                    autoComplete: 'email',
                    required: method === 'PAYMOB',
                  },
                  method === 'COD',
                )}
              </div>
            </section>

            <section className="checkout-card">
              <h2 className="form-section-title">
                <MapPin size={27} />
                {tr('عنوان التسليم', 'Delivery address')}
              </h2>
              <div className="checkout-grid">
                <label className="checkout-field full">
                  <span>{tr('الدولة', 'Country')}</span>
                  <Select
                    className="field"
                    value="EG"
                    onChange={() => {}}
                    aria-label={tr('الدولة', 'Country')}
                  >
                    <option value="EG">{tr('مصر', 'Egypt')}</option>
                  </Select>
                </label>
                <label className="checkout-field">
                  <span>
                    {tr('المحافظة', 'Governorate')}
                    <b aria-hidden="true"> *</b>
                  </span>
                  <Select
                    className="field"
                    required
                    value={zoneId}
                    onChange={(e) => setZoneId(e.target.value)}
                    aria-invalid={errors.governorate ? true : undefined}
                  >
                    <option value="">{tr('اختر المحافظة', 'Choose a governorate')}</option>
                    {zones.data?.map((z) => (
                      <option key={z.id} value={z.id}>
                        {z.governorate}
                      </option>
                    ))}
                  </Select>
                  {errors.governorate && (
                    <small className="text-danger">{errors.governorate}</small>
                  )}
                </label>
                {zones.isError && (
                  <p className="full text-danger" role="alert">
                    {tr('تعذر تحميل مناطق الشحن.', 'Could not load shipping areas.')}{' '}
                    <button type="button" onClick={() => void zones.refetch()}>
                      {tr('إعادة المحاولة', 'Retry')}
                    </button>
                  </p>
                )}
                {field('city', tr('المدينة / المنطقة', 'City / area'), {
                  autoComplete: 'address-level2',
                  maxLength: 120,
                })}
                {field('address_line1', tr('العنوان', 'Address'), {
                  autoComplete: 'address-line1',
                  full: true,
                  maxLength: 200,
                })}
                {field(
                  'address_line2',
                  tr('تفاصيل إضافية للعنوان', 'Apartment, floor, landmark'),
                  { autoComplete: 'address-line2', full: true, maxLength: 200 },
                  true,
                )}
                <label className="checkout-field full">
                  <span>
                    {tr('ملاحظات التوصيل', 'Delivery notes')}
                    <em> ({tr('اختياري', 'optional')})</em>
                  </span>
                  <textarea
                    name="notes"
                    className="field"
                    rows={2}
                    maxLength={1000}
                    placeholder={tr('أي تعليمات خاصة بعملية التسليم', 'Any delivery instructions')}
                  />
                </label>
              </div>
            </section>

            <section className="checkout-card">
              <h2 className="form-section-title">
                <Truck size={27} />
                {tr('الشحن', 'Shipping')}
              </h2>
              <div className="checkout-shipping">
                <Check size={23} />
                <span>
                  <strong>{tr('توصيل عادي', 'Standard delivery')}</strong>
                  <small>
                    {tr('تُحسب رسوم الشحن حسب المحافظة', 'Shipping is calculated by governorate')}
                  </small>
                </span>
                <b>{fee === null ? '—' : price(fee)}</b>
              </div>
            </section>
            <section className="checkout-card">
              <h2 className="form-section-title">
                <Wallet size={27} />
                {tr('طريقة الدفع', 'Payment method')}
              </h2>
              <div
                className="pay-options"
                role="radiogroup"
                aria-label={tr('طريقة الدفع', 'Payment method')}
              >
                {(
                  [
                    [
                      'COD',
                      Banknote,
                      tr('الدفع عند الاستلام', 'Cash on delivery'),
                      tr('ادفعوا نقدًا عند استلام الطلب.', 'Pay in cash when your order arrives.'),
                    ],
                    [
                      'PAYMOB',
                      CreditCard,
                      tr('الدفع الإلكتروني', 'Pay online'),
                      tr(
                        'بطاقة أو محفظة إلكترونية عبر Paymob.',
                        'Card or mobile wallet via Paymob.',
                      ),
                    ],
                  ] as const
                ).map(([value, Icon, title, hint]) => (
                  <label
                    key={value}
                    className={cx('pay-option', method === value && 'is-selected')}
                  >
                    <input
                      type="radio"
                      name="payment_method"
                      value={value}
                      checked={method === value}
                      onChange={() => setMethod(value)}
                    />
                    <Icon size={26} strokeWidth={1.3} aria-hidden="true" />
                    <span>
                      <strong>{title}</strong>
                      <small>{hint}</small>
                    </span>
                  </label>
                ))}
              </div>
            </section>
            <div className="absolute -start-[9999px]" aria-hidden="true">
              <label>
                Website
                <input name="website" tabIndex={-1} autoComplete="off" />
              </label>
            </div>
          </div>

          <aside className="cart-summary" aria-labelledby="checkout-summary-title">
            <h2 id="checkout-summary-title">{tr('ملخص الطلب', 'Order summary')}</h2>
            <ul className="checkout-items">
              {lines.map((l) => (
                <li key={l.key}>
                  <span className="tile">
                    {l.image && <img className="tile-img" src={l.image} alt="" />}
                  </span>
                  <span>
                    <strong>{l.name}</strong>
                    <small>
                      {l.finish?.name}
                      {l.finish ? ' · ' : ''}
                      <span className="num">× {l.qty}</span>
                    </small>
                    {l.personalization && (
                      <small>{designSummary(l.personalization, lang)}</small>
                    )}
                  </span>
                  {price(l.unitPrice * l.qty)}
                </li>
              ))}
            </ul>
            <dl>
              <div>
                <dt>{tr('إجمالي المنتجات', 'Items')}</dt>
                <dd>{price(subtotal)}</dd>
              </div>
              <div>
                <dt>{tr('رسوم الشحن', 'Shipping')}</dt>
                <dd>
                  {fee === null ? (
                    <span className="text-fg-muted">
                      {tr('اختر المحافظة', 'Choose governorate')}
                    </span>
                  ) : fee === 0 ? (
                    tr('مجاني', 'Free')
                  ) : (
                    price(fee)
                  )}
                </dd>
              </div>
              <div className="cart-summary-total">
                <dt>{tr('الإجمالي النهائي', 'Total')}</dt>
                <dd>{price(subtotal + (fee ?? 0))}</dd>
              </div>
            </dl>
            {(itemErrors.length > 0 || (mutation.isError && !Object.keys(errors).length)) && (
              <div role="alert" className="text-sm text-danger">
                {itemErrors.length > 0 ? (
                  <ul>
                    {itemErrors.map((m, i) => (
                      <li key={i}>{m}</li>
                    ))}
                  </ul>
                ) : (
                  (errorDetail(mutation.error) ??
                  tr(
                    'تعذّر إتمام الطلب. يرجى المحاولة مرة أخرى.',
                    'We could not place your order. Please try again.',
                  ))
                )}
              </div>
            )}
            <CancelPolicy className="checkout-cancel-policy" />
            <label className="checkout-consent">
              <input type="checkbox" required name="terms" />
              <span>
                {tr('أوافق على', 'I agree to the')}{' '}
                <Link to={lp(lang, '/legal/terms')}>{tr('الشروط', 'terms')}</Link> {tr('و', 'and')}{' '}
                <Link to={lp(lang, '/legal/privacy')}>
                  {tr('سياسة الخصوصية', 'privacy policy')}
                </Link>
              </span>
            </label>
            <button
              type="submit"
              className="k-btn k-btn-primary w-full"
              disabled={mutation.isPending || !zone || zones.isError}
            >
              {mutation.isPending
                ? tr('جارٍ تأكيد الطلب…', 'Placing order…')
                : tr('تأكيد الطلب', 'Place order')}
            </button>
            <p className="text-xs text-fg-muted">
              {tr(
                'تُراجع الأسعار ورسوم الشحن النهائية عند تأكيد الطلب.',
                'Final prices and shipping are confirmed when you place the order.',
              )}
            </p>
          </aside>
        </form>
      </div>
    </div>
  )
}
