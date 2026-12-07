import { ShieldCheck } from 'lucide-react'
import { formatDateTime, useCancelTerms } from '@/lib/cancelTerms'
import { cx, formatNumber } from '@/lib/format'
import { useLang } from '@/lib/useLang'

/**
 * The cancellation & refund policy, shown the same way wherever the customer commits to an
 * order: beside “Place order”, on the test payment page, and on the order page.
 */
export function CancelPolicy({
  className,
  freeUntil,
}: {
  className?: string
  /** On the order page: the exact time the free window ends. */
  freeUntil?: string
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { hours, percent } = useCancelTerms()
  const h = formatNumber(hours, lang)
  const pct = `${formatNumber(percent, lang)}%`
  return (
    <aside className={cx('cancel-policy', className)} aria-labelledby="cancel-policy-title">
      <h3 id="cancel-policy-title">
        <ShieldCheck size={20} strokeWidth={1.5} aria-hidden="true" />
        {tr('سياسة الإلغاء والاسترداد', 'Cancellation & refund policy')}
      </h3>
      <ul>
        <li>
          {freeUntil
            ? tr(
                `إلغاء مجاني واسترداد كامل المبلغ حتى ${formatDateTime(freeUntil, lang)}.`,
                `Free cancellation with a full refund until ${formatDateTime(freeUntil, lang)}.`,
              )
            : tr(
                `إلغاء مجاني واسترداد كامل المبلغ خلال ${h} ساعة من وقت الطلب.`,
                `Free cancellation with a full refund within ${h} hours of ordering.`,
              )}
        </li>
        <li>
          {tr(
            `بعد ذلك يُخصم ${pct} من إجمالي الطلب المدفوع إلكترونيًا ويُرد الباقي.`,
            `After that, ${pct} of an online-paid order is kept and the rest refunded.`,
          )}
        </li>
        <li>
          {tr(
            'الدفع عند الاستلام: الإلغاء بدون أي رسوم.',
            'Cash on delivery: cancelling costs nothing.',
          )}
        </li>
        <li>
          {tr('لا يمكن إلغاء الطلب بعد شحنه.', 'An order cannot be cancelled once it has shipped.')}
        </li>
      </ul>
    </aside>
  )
}
