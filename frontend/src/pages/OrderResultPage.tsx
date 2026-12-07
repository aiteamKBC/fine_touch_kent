import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  ArrowRight,
  Ban,
  Box,
  Calculator,
  Check,
  Clock3,
  ClipboardList,
  CreditCard,
  Headset,
  MapPin,
  MessageCircle,
  RotateCcw,
  Truck,
  Wallet,
  X,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { CancelPolicy } from '@/components/order/CancelPolicy'
import { ButtonLink } from '@/components/ui/Button'
import { Modal } from '@/components/ui/Modal'
import { apiGet, apiPost, ApiError, errorDetail } from '@/lib/api'
import { formatDateTime } from '@/lib/cancelTerms'
import { cx, formatNumber, formatPrice } from '@/lib/format'
import { useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { whatsappLink } from '@/lib/whatsapp'
import { useMyOrders } from '@/stores/orders'
import { useDemoLabels } from '@/stores/preview'
import { useTheme } from '@/stores/theme'

type Fulfillment = 'NEW' | 'PROCESSING' | 'SHIPPED' | 'DELIVERED' | 'CANCELLED'

type OrderStatus = {
  payment_review_required?: boolean
  payment_retry_allowed?: boolean
  reference: string
  payment_method: 'COD' | 'PAYMOB'
  payment_status: 'PENDING' | 'PAID' | 'FAILED' | 'REFUNDED'
  fulfillment_status: Fulfillment
  subtotal: string
  shipping_fee: string
  total: string
  currency: string
  created_at: string
  items: {
    product_slug: string
    name: string
    collection_name: string
    finish_name: string | null
    qty: number
    unit_price: string
    line_total: string
    image: string | null
    personalization?: { line1?: string; line2?: string } | null
  }[]
  delivery?: { name: string; governorate: string; city: string; address: string }
  /** Customer cancellation: the terms now, and once cancelled, the refund. */
  cancellation?: {
    allowed: boolean
    free_until: string
    within_free_window: boolean
    fee_percent: number
    /** Kept if cancelled now (paid online orders after the free window only). */
    fee: string
    /** Refunded if cancelled now; "0" when nothing was paid. */
    refund: string
    cancelled_at: string | null
    cancelled_fee: string
    /** Owed and not yet sent; null when nothing is owed (or it was sent). */
    refund_due: string | null
    refunded_at: string | null
  }
}

const STEPS: Exclude<Fulfillment, 'CANCELLED'>[] = ['NEW', 'PROCESSING', 'SHIPPED', 'DELIVERED']

/**
 * Order result (spec §9.9) from the approved design (23). Reads the status from the API; for
 * online payments the webhook decides, so a pending payment is polled for a minute.
 */
export default function OrderResultPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const Back = lang === 'ar' ? ArrowLeft : ArrowRight
  const theme = useTheme((s) => s.theme)
  const demo = useDemoLabels()
  const [params] = useSearchParams()
  const ref = params.get('ref') ?? ''
  const token = params.get('token') ?? ''
  const { data: settings } = useSettings()
  const stepsRef = useRef<HTMLOListElement>(null)
  const [trackingMessage, setTrackingMessage] = useState('')
  const status = useQuery({
    queryKey: ['order-status', ref, token, lang],
    queryFn: () =>
      apiGet<OrderStatus>(
        `orders/${encodeURIComponent(ref)}/status/?token=${encodeURIComponent(token)}`,
        lang,
      ),
    enabled: Boolean(ref && token),
    retry: false,
    refetchInterval: (q) => {
      const d = q.state.data
      const young = q.state.dataUpdateCount < 15
      return d?.payment_method === 'PAYMOB' && d.payment_status === 'PENDING' && young
        ? 4000
        : false
    },
  })
  const retry = useMutation({
    mutationFn: () =>
      apiPost<{ checkout_url: string | null }>(
        `orders/${encodeURIComponent(ref)}/retry-payment/`,
        { token },
        lang,
      ),
    onSuccess: (r) => r.checkout_url && window.location.assign(r.checkout_url),
  })
  const queryClient = useQueryClient()
  const [confirmCancel, setConfirmCancel] = useState(false)
  const cancel = useMutation({
    mutationFn: () =>
      apiPost<OrderStatus>(`orders/${encodeURIComponent(ref)}/cancel/`, { token }, lang),
    onSuccess: (updated) => {
      queryClient.setQueryData(['order-status', ref, token, lang], updated)
      setConfirmCancel(false)
    },
  })

  const order = status.data
  const { remember } = useMyOrders()
  // Opening a previous order must not clear a new shopping cart.
  useEffect(() => {
    if (!order) return
    remember({ reference: order.reference, token, total: order.total, createdAt: order.created_at })
  }, [order, remember, token])

  const failed = order?.payment_status === 'FAILED'
  const awaiting = order?.payment_method === 'PAYMOB' && order.payment_status === 'PENDING'
  const cancelled = order?.fulfillment_status === 'CANCELLED'
  const terms = order?.cancellation
  const canCancel = Boolean(terms?.allowed && !cancelled && !order?.payment_review_required)
  const whatsapp = whatsappLink(
    settings?.site.whatsapp,
    tr(`مرحبًا، أستفسر عن طلبي رقم ${ref}`, `Hello, I have a question about my order ${ref}`),
  )
  const hero = settings?.media_slots.HERO_MAIN

  const methodLabel =
    order?.payment_method === 'PAYMOB'
      ? tr('الدفع الإلكتروني', 'Online payment')
      : tr('الدفع عند الاستلام', 'Cash on delivery')
  const paymentLabel = {
    PENDING:
      order?.payment_method === 'PAYMOB'
        ? tr('بانتظار التأكيد', 'Awaiting confirmation')
        : tr('غير مدفوع', 'Unpaid'),
    PAID: tr('مدفوع', 'Paid'),
    FAILED: tr('لم يتم الدفع', 'Payment failed'),
    REFUNDED: tr('مسترد', 'Refunded'),
  }[order?.payment_status ?? 'PENDING']
  const fulfillmentLabel: Record<Fulfillment, string> = {
    NEW: tr('جديد', 'New'),
    PROCESSING: tr('قيد التجهيز', 'Processing'),
    SHIPPED: tr('تم الشحن', 'Shipped'),
    DELIVERED: tr('تم التسليم', 'Delivered'),
    CANCELLED: tr('ملغي', 'Cancelled'),
  }
  const stepLabel: Record<(typeof STEPS)[number], string> = {
    NEW: tr('تم استلام الطلب', 'Order received'),
    PROCESSING: tr('قيد التجهيز', 'Being prepared'),
    SHIPPED: tr('تم الشحن', 'Shipped'),
    DELIVERED: tr('تم التسليم', 'Delivered'),
  }
  const current = order && !cancelled ? STEPS.indexOf(order.fulfillment_status as never) : -1

  // The reference kept on one line and left-to-right inside Arabic text (KO‑2026‑000021).
  const refLabel = order ? `⁦${order.reference.replace(/-/g, '‑')}⁩` : ''
  const notFound =
    !ref || !token || (status.error instanceof ApiError && status.error.status === 404)
  const money = (value: string) => formatPrice(Number(value), lang)

  return (
    <div className="order-v2">
      <div className="order-v2-banner" aria-hidden="true">
        <img
          src={hero?.renditions.large ?? hero?.src ?? `/images/ref/hero-${theme}.webp`}
          alt=""
          decoding="async"
        />
      </div>

      <div className="container-k" aria-live="polite">
        {notFound ? (
          <section className="order-v2-empty">
            <h1>{tr('لم نجد هذا الطلب', 'We could not find this order')}</h1>
            <p>
              {tr(
                'تأكدوا من الرابط المرسل إليكم، أو تواصلوا معنا برقم الطلب.',
                'Check the link you received, or contact us with your order reference.',
              )}
            </p>
            <ButtonLink to={lp(lang, '/sets')}>
              {tr('متابعة التسوق', 'Continue shopping')}
            </ButtonLink>
          </section>
        ) : !order ? (
          <div className="min-h-[50vh]" aria-busy="true" />
        ) : (
          <div className="order-v2-grid">
            <div className="order-v2-main">
              <header className="order-v2-head">
                <Link className="page-back-button order-result-back" to={lp(lang, '/orders')}>
                  {lang === 'ar' ? (
                    <ArrowRight size={18} aria-hidden="true" />
                  ) : (
                    <ArrowLeft size={18} aria-hidden="true" />
                  )}
                  {tr('رجوع لطلباتي', 'Back to my orders')}
                </Link>
                <div className="order-v2-title">
                  <span aria-hidden="true" />
                  <i
                    className={cx('order-v2-mark', (failed || cancelled) && 'is-failed')}
                    aria-hidden="true"
                  >
                    {cancelled ? (
                      <Ban size={26} strokeWidth={2} />
                    ) : failed ? (
                      <X size={26} strokeWidth={2} />
                    ) : awaiting ? (
                      <Clock3 size={26} strokeWidth={2} />
                    ) : (
                      <Check size={26} strokeWidth={2} />
                    )}
                  </i>
                  <h1>
                    {cancelled
                      ? tr('تم إلغاء طلبكم', 'Your order is cancelled')
                      : failed
                        ? tr('لم تكتمل عملية الدفع', 'Your payment did not go through')
                        : awaiting
                          ? tr('نؤكد عملية الدفع…', 'Confirming your payment…')
                          : tr('تم تسجيل طلبكم', 'Your order is registered')}
                  </h1>
                  <span aria-hidden="true" />
                </div>
                <p className="order-v2-ref">
                  {tr('رقم الطلب', 'Order number')}{' '}
                  <strong className="num" dir="ltr">
                    {order.reference}
                  </strong>
                  {demo && <span className="order-v2-demo">{tr('طلب تجريبي', 'Trial order')}</span>}
                </p>
                {failed && (
                  <p className="order-v2-note">
                    {tr(
                      'لم يتم تأكيد الدفع لهذا الطلب. يمكنكم إعادة المحاولة أو التواصل معنا إذا ظهر خصم في حسابكم.',
                      'Payment has not been confirmed for this order. Retry, or contact us if a charge appears on your account.',
                    )}
                  </p>
                )}
                {order.payment_review_required && (
                  <p className="order-v2-note" role="status">
                    {tr(
                      'جاري مراجعة حالة الدفع. احتفظوا برقم الطلب وتواصلوا معنا قبل بدء عملية دفع جديدة.',
                      'Your payment needs verification. Keep your order reference and contact us before starting a new payment.',
                    )}
                  </p>
                )}
              </header>

              <ul className="order-v2-chips">
                <li className="is-olive">
                  <Box size={22} strokeWidth={1.4} aria-hidden="true" />
                  {tr('حالة الطلب:', 'Order status:')}{' '}
                  <strong>{fulfillmentLabel[order.fulfillment_status]}</strong>
                </li>
                <li className={cx(order.payment_status === 'PAID' ? 'is-olive' : 'is-rust')}>
                  <CreditCard size={22} strokeWidth={1.4} aria-hidden="true" />
                  {tr('حالة الدفع:', 'Payment status:')} <strong>{paymentLabel}</strong>
                </li>
                <li>
                  <Wallet size={22} strokeWidth={1.4} aria-hidden="true" />
                  <strong>{methodLabel}</strong>
                </li>
              </ul>

              {cancelled ? (
                <div className="order-cancelled" role="status">
                  {terms?.refunded_at ? (
                    <p>
                      {tr(
                        `تم رد ${money(String(Number(order.total) - Number(terms.cancelled_fee)))} إلى وسيلة الدفع التي استخدمتموها بتاريخ ${formatDateTime(terms.refunded_at, lang)}.`,
                        `${money(String(Number(order.total) - Number(terms.cancelled_fee)))} was refunded to your payment method on ${formatDateTime(terms.refunded_at, lang)}.`,
                      )}
                    </p>
                  ) : terms?.refund_due ? (
                    <>
                      <p>
                        <strong>
                          {tr(
                            `سيتم رد ${money(terms.refund_due)} إليكم.`,
                            `${money(terms.refund_due)} will be refunded to you.`,
                          )}
                        </strong>{' '}
                        {tr(
                          'يعود المبلغ إلى نفس البطاقة أو المحفظة التي دفعتم بها، بعد مراجعة الإلغاء من فريقنا. يظهر في حسابكم عادةً خلال 7 إلى 14 يوم عمل حسب البنك.',
                          'It goes back to the same card or wallet you paid with, once our team has reviewed the cancellation. It usually shows in your account within 7 to 14 working days, depending on your bank.',
                        )}
                      </p>
                      {Number(terms.cancelled_fee) > 0 && (
                        <p>
                          {tr(
                            `تم خصم ${money(terms.cancelled_fee)} (${formatNumber(terms.fee_percent, lang)}%) لأن الإلغاء تم بعد انتهاء مدة الإلغاء المجاني.`,
                            `${money(terms.cancelled_fee)} (${formatNumber(terms.fee_percent, lang)}%) was kept because the order was cancelled after the free cancellation window.`,
                          )}
                        </p>
                      )}
                    </>
                  ) : terms?.cancelled_at ? (
                    <p>
                      {tr(
                        'تم إلغاء الطلب بناءً على طلبكم. لم يتم دفع أي مبلغ، فلا يوجد ما يُسترد.',
                        'The order was cancelled at your request. Nothing was paid, so there is nothing to refund.',
                      )}
                    </p>
                  ) : (
                    <p>
                      {tr(
                        'تم إلغاء هذا الطلب. تواصلوا معنا لأي استفسار.',
                        'This order was cancelled. Contact us with any question.',
                      )}
                    </p>
                  )}
                </div>
              ) : (
                <ol
                  ref={stepsRef}
                  tabIndex={-1}
                  className="order-v2-steps"
                  aria-label={tr('مراحل الطلب', 'Order progress')}
                >
                  {STEPS.map((step, i) => (
                    <li
                      key={step}
                      className={cx(i <= current && 'is-done', i === current && 'is-current')}
                      aria-current={i === current ? 'step' : undefined}
                    >
                      <i aria-hidden="true">
                        {i <= current && <Check size={16} strokeWidth={2.2} />}
                      </i>
                      <span>{stepLabel[step]}</span>
                    </li>
                  ))}
                </ol>
              )}

              <section className="order-v2-card" aria-labelledby="order-items-title">
                <h2 id="order-items-title">
                  <Box size={22} strokeWidth={1.4} aria-hidden="true" />
                  {tr('تفاصيل الطلب', 'Order details')}
                </h2>
                <div className="order-v2-table-wrap">
                  <table className="order-v2-table">
                    <thead>
                      <tr>
                        <th scope="col">{tr('المنتج', 'Product')}</th>
                        <th scope="col">{tr('الكمية', 'Qty')}</th>
                        <th scope="col">{tr('السعر', 'Price')}</th>
                        <th scope="col">{tr('الإجمالي', 'Total')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {order.items.map((item, i) => (
                        <tr key={`${item.product_slug}-${i}`}>
                          <th scope="row">
                            <Link to={lp(lang, `/products/${item.product_slug}`)}>
                              <span className="order-v2-thumb">
                                {item.image && <img src={item.image} alt="" loading="lazy" />}
                              </span>
                              <span>
                                {item.name}
                                {item.personalization?.line1 && (
                                  <small>
                                    {item.personalization.line1} {item.personalization.line2}
                                  </small>
                                )}
                                {item.finish_name && <small>{item.finish_name}</small>}
                              </span>
                            </Link>
                          </th>
                          <td className="num">{formatNumber(item.qty, lang)}</td>
                          <td className="num">{money(item.unit_price)}</td>
                          <td className="num">{money(item.line_total)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              <div className="order-v2-actions">
                {order.payment_retry_allowed ? (
                  <button
                    type="button"
                    className="k-btn k-btn-primary"
                    onClick={() => retry.mutate()}
                    disabled={retry.isPending}
                  >
                    <RotateCcw size={18} strokeWidth={1.5} aria-hidden="true" />
                    {failed
                      ? tr('إعادة محاولة الدفع', 'Retry payment')
                      : tr('استكمال الدفع', 'Continue payment')}
                  </button>
                ) : (
                  <button
                    type="button"
                    className="k-btn k-btn-primary"
                    disabled={status.isFetching}
                    onClick={async () => {
                      setTrackingMessage('')
                      const result = await status.refetch()
                      setTrackingMessage(
                        result.isError
                          ? tr(
                              'تعذّر تحديث الحالة. حاول مرة أخرى.',
                              'Could not refresh the status. Please try again.',
                            )
                          : tr('تم تحديث حالة الطلب: ', 'Order status updated: ') +
                              fulfillmentLabel[result.data!.fulfillment_status],
                      )
                      stepsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
                      stepsRef.current?.focus({ preventScroll: true })
                    }}
                  >
                    <Truck size={19} strokeWidth={1.5} aria-hidden="true" />
                    {status.isFetching
                      ? tr('جاري التحديث…', 'Updating…')
                      : tr('متابعة الطلب', 'Track order')}
                  </button>
                )}
                <Link className="k-btn k-btn-outline" to={lp(lang, '/orders')}>
                  <ClipboardList size={19} strokeWidth={1.5} aria-hidden="true" />
                  {tr('طلباتي', 'My orders')}
                </Link>
              </div>
              {canCancel && (
                <p className="order-cancel-row">
                  <button
                    type="button"
                    className="order-cancel-button"
                    onClick={() => {
                      cancel.reset()
                      setConfirmCancel(true)
                    }}
                    aria-haspopup="dialog"
                  >
                    <Ban size={18} strokeWidth={1.6} aria-hidden="true" />
                    {tr('إلغاء الطلب', 'Cancel the order')}
                  </button>
                  <small>
                    {terms?.within_free_window
                      ? tr(
                          `مجانًا حتى ${formatDateTime(terms.free_until, lang)}`,
                          `Free until ${formatDateTime(terms.free_until, lang)}`,
                        )
                      : Number(terms?.fee) > 0
                        ? tr(
                            `يُخصم ${formatNumber(terms!.fee_percent, lang)}% عند الإلغاء الآن`,
                            `${formatNumber(terms!.fee_percent, lang)}% is kept if you cancel now`,
                          )
                        : tr('بدون رسوم', 'No charge')}
                  </small>
                </p>
              )}
              {trackingMessage && (
                <p className="order-v2-note" role="status">
                  {trackingMessage}
                </p>
              )}
              {retry.isError && (
                <p role="alert" className="mt-3 text-center text-sm text-danger">
                  {tr(
                    'تعذّر بدء الدفع الآن. يرجى المحاولة لاحقًا أو التواصل معنا.',
                    'Payment could not be started. Please try later or contact us.',
                  )}
                </p>
              )}
              <p className="order-v2-continue">
                <Link to={lp(lang, '/sets')}>
                  {tr('متابعة التسوق', 'Continue shopping')}
                  <Back size={18} strokeWidth={1.5} aria-hidden="true" />
                </Link>
              </p>
            </div>

            <Modal
              open={confirmCancel}
              onClose={() => setConfirmCancel(false)}
              title={tr(`إلغاء الطلب ${refLabel}؟`, `Cancel order ${refLabel}?`)}
            >
              <div className="order-cancel-dialog">
                <p>
                  {Number(terms?.refund ?? 0) === 0
                    ? tr(
                        'لم يتم دفع أي مبلغ لهذا الطلب، فالإلغاء بدون أي رسوم.',
                        'Nothing has been paid for this order, so cancelling costs nothing.',
                      )
                    : terms?.within_free_window
                      ? tr(
                          `ما زلتم في مدة الإلغاء المجاني: سيُرد لكم المبلغ كاملًا ${money(terms.refund)} إلى نفس وسيلة الدفع.`,
                          `You are within the free cancellation window: the full ${money(terms.refund)} goes back to your payment method.`,
                        )
                      : tr(
                          `انتهت مدة الإلغاء المجاني، فسيُخصم ${formatNumber(terms!.fee_percent, lang)}% (${money(terms!.fee)}) ويُرد لكم ${money(terms!.refund)} إلى نفس وسيلة الدفع.`,
                          `The free cancellation window has ended: ${formatNumber(terms!.fee_percent, lang)}% (${money(terms!.fee)}) is kept and ${money(terms!.refund)} goes back to your payment method.`,
                        )}
                </p>
                <p className="order-cancel-dialog-warn">
                  {tr('لا يمكن التراجع عن الإلغاء.', 'A cancellation cannot be undone.')}
                </p>
                {cancel.isError && (
                  <p role="alert" className="text-danger">
                    {errorDetail(cancel.error) ??
                      tr(
                        'تعذّر إلغاء الطلب الآن. حاولوا مرة أخرى أو تواصلوا معنا.',
                        'The order could not be cancelled right now. Try again or contact us.',
                      )}
                  </p>
                )}
                <div className="order-cancel-dialog-actions">
                  <button
                    type="button"
                    className="k-btn order-cancel-confirm"
                    onClick={() => cancel.mutate()}
                    disabled={cancel.isPending}
                  >
                    {cancel.isPending
                      ? tr('جارٍ الإلغاء…', 'Cancelling…')
                      : tr('تأكيد الإلغاء', 'Confirm cancellation')}
                  </button>
                  <button
                    type="button"
                    className="k-btn k-btn-outline"
                    onClick={() => setConfirmCancel(false)}
                  >
                    {tr('الاحتفاظ بالطلب', 'Keep the order')}
                  </button>
                </div>
              </div>
            </Modal>

            <aside className="order-v2-side">
              {order.delivery && (
                <section className="order-v2-card">
                  <h2>
                    <MapPin size={22} strokeWidth={1.4} aria-hidden="true" />
                    {tr('بيانات التوصيل', 'Delivery details')}
                  </h2>
                  <dl className="order-v2-dl">
                    <div>
                      <dt>{tr('العميل:', 'Customer:')}</dt>
                      <dd>{order.delivery.name}</dd>
                    </div>
                    <div>
                      <dt>{tr('المدينة:', 'City:')}</dt>
                      <dd>
                        {[order.delivery.city, order.delivery.governorate]
                          .filter((v, i, all) => v && v !== '—' && all.indexOf(v) === i)
                          .join(tr('، ', ', '))}
                      </dd>
                    </div>
                    <div>
                      <dt>{tr('العنوان:', 'Address:')}</dt>
                      <dd>{order.delivery.address}</dd>
                    </div>
                  </dl>
                </section>
              )}
              <section className="order-v2-card">
                <h2>
                  <Calculator size={22} strokeWidth={1.4} aria-hidden="true" />
                  {tr('ملخص الطلب', 'Order summary')}
                </h2>
                <dl className="order-v2-dl is-money">
                  <div>
                    <dt>{tr('إجمالي المنتجات', 'Items')}</dt>
                    <dd className="num">{money(order.subtotal)}</dd>
                  </div>
                  <div>
                    <dt>{tr('تكلفة الشحن', 'Shipping')}</dt>
                    <dd className="num">
                      {Number(order.shipping_fee) === 0
                        ? tr('مجاني', 'Free')
                        : money(order.shipping_fee)}
                    </dd>
                  </div>
                </dl>
                <p className="order-v2-total">
                  <span>{tr('الإجمالي', 'Total')}</span>
                  <strong className="num">{money(order.total)}</strong>
                </p>
              </section>
              {!cancelled && (
                <CancelPolicy
                  className="order-v2-card"
                  freeUntil={terms?.within_free_window ? terms.free_until : undefined}
                />
              )}
              <section className="order-v2-card is-olive">
                <h2>
                  <Headset size={24} strokeWidth={1.4} aria-hidden="true" />
                  {tr('تعديل الطلب أو الاستفسار', 'Change the order or ask a question')}
                </h2>
                <p>
                  {tr(
                    'يمكنكم تعديل الطلب أو الاستفسار عن أي تفاصيل متعلقة به من خلال التواصل معنا.',
                    'You can change the order or ask about any of its details by contacting us.',
                  )}
                </p>
                {whatsapp ? (
                  <a
                    href={whatsapp}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="k-btn k-btn-primary"
                  >
                    <MessageCircle size={19} strokeWidth={1.5} aria-hidden="true" />
                    {tr('تواصل معنا', 'Contact us')}
                  </a>
                ) : (
                  <Link to={lp(lang, '/contact')} className="k-btn k-btn-primary">
                    <MessageCircle size={19} strokeWidth={1.5} aria-hidden="true" />
                    {tr('تواصل معنا', 'Contact us')}
                  </Link>
                )}
              </section>
            </aside>
          </div>
        )}
      </div>
    </div>
  )
}
