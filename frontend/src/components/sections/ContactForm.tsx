import { Select } from '@/components/ui/Select'
import { useMutation } from '@tanstack/react-query'
import { Send } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { apiPost, ApiError, errorDetail, fieldErrors } from '@/lib/api'
import { cx } from '@/lib/format'
import { useLang } from '@/lib/useLang'
import { getUtm } from '@/lib/utm'

const SUBJECTS = [
  ['general', 'استفسار عام', 'General enquiry'],
  ['quote', 'عرض سعر', 'Quotation'],
  ['corporate', 'طلب مؤسسي', 'Corporate request'],
  ['after_sales', 'خدمة ما بعد البيع', 'After-sales'],
] as const

/**
 * Contact form (spec §9.8) → POST /api/contact/. `compact` is the short home version from
 * the design: name, email and message on two rows with the send button beside them.
 */
export function ContactForm({
  compact = false,
  home = false,
  extraAction,
  submitLabel,
}: {
  compact?: boolean
  /** The home design (21): labelled name, phone, email and message, no subject. */
  home?: boolean
  /** Shown beside the send button (home: WhatsApp). */
  extraAction?: ReactNode
  submitLabel?: string
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const mutation = useMutation({
    mutationFn: (data: Record<string, unknown>) => apiPost<{ ok: boolean }>('contact/', data, lang),
    onError: (error) => setErrors(fieldErrors(error)),
    onSuccess: () => setErrors({}),
  })

  if (mutation.isSuccess)
    return (
      <div className={cx('contact-card', compact && 'is-compact', home && 'is-home')} role="status">
        <h3 className="text-xl font-medium">{tr('شكرًا لتواصلكم', 'Thank you for your message')}</h3>
        <p className="mt-2 text-fg-muted">
          {tr(
            'وصلتنا رسالتكم وسنرد عليكم قريبًا.',
            'We have received your message and will reply soon.',
          )}
        </p>
      </div>
    )

  const fail =
    mutation.isError && !Object.keys(errors).length
      ? errorDetail(mutation.error) ||
        (mutation.error instanceof ApiError && mutation.error.status === 429
          ? tr('محاولات كثيرة. يرجى الانتظار دقيقة.', 'Too many attempts. Please wait a minute.')
          : tr('تعذر الإرسال. يرجى المحاولة مرة أخرى.', 'Unable to send. Please try again.'))
      : ''

  const input = (name: string, label: string, props: Record<string, unknown> = {}) => (
    <label className="contact-field">
      <span className={compact ? 'sr-only' : 'contact-label'}>{label}</span>
      <input
        name={name}
        className="field"
        placeholder={compact ? label : undefined}
        aria-invalid={errors[name] ? true : undefined}
        {...props}
      />
      {errors[name] && <small className="text-danger">{errors[name]}</small>}
    </label>
  )

  return (
    <form
      className={cx('contact-card', compact && 'is-compact', home && 'is-home')}
      onSubmit={(event) => {
        event.preventDefault()
        if (mutation.isPending) return
        const form = new FormData(event.currentTarget)
        const value = (key: string) => String(form.get(key) ?? '').trim()
        mutation.mutate({
          name: value('name'),
          email: value('email'),
          phone: value('phone'),
          subject: value('subject') || 'general',
          message: value('message'),
          website: value('website'),
          utm: getUtm(),
        })
      }}
    >
      <div className="contact-grid">
        {input('name', tr('الاسم', 'Name'), {
          required: true,
          maxLength: 120,
          autoComplete: 'name',
        })}
        {input('email', tr('البريد الإلكتروني', 'Email'), {
          type: 'email',
          autoComplete: 'email',
          required: compact,
        })}
        {!compact &&
          input('phone', tr('رقم الهاتف', 'Phone'), {
            type: 'tel',
            dir: 'ltr',
            autoComplete: 'tel',
          })}
        {!compact && !home && (
          <label className="contact-field">
            <span className="contact-label">{tr('الموضوع', 'Subject')}</span>
            <Select name="subject" className="field" defaultValue="general">
              {SUBJECTS.map(([value, ar, en]) => (
                <option key={value} value={value}>
                  {tr(ar, en)}
                </option>
              ))}
            </Select>
          </label>
        )}
        <label className="contact-field contact-message">
          <span className={compact ? 'sr-only' : 'contact-label'}>
            {home ? tr('رسالتكم', 'Your message') : tr('رسالتك', 'Your message')}
          </span>
          <textarea
            name="message"
            className="field"
            rows={compact ? 1 : home ? 3 : 5}
            maxLength={3000}
            required
            placeholder={compact ? tr('رسالتك', 'Your message') : undefined}
            aria-invalid={errors.message ? true : undefined}
          />
          {errors.message && <small className="text-danger">{errors.message}</small>}
        </label>
        {home ? (
          <div className="contact-home-actions">
            <button type="submit" className="k-btn k-btn-primary" disabled={mutation.isPending}>
              <Send size={16} strokeWidth={1.5} aria-hidden="true" />
              {mutation.isPending
                ? tr('جارٍ الإرسال…', 'Sending…')
                : submitLabel || tr('إرسال الاستفسار', 'Send enquiry')}
            </button>
            {extraAction}
          </div>
        ) : (
          <button
            type="submit"
            className="btn btn-primary contact-send"
            disabled={mutation.isPending}
          >
            {mutation.isPending ? tr('جارٍ الإرسال…', 'Sending…') : tr('إرسال', 'Send')}
          </button>
        )}
      </div>
      <div className="absolute -start-[9999px]" aria-hidden="true">
        <label>
          Website
          <input name="website" tabIndex={-1} autoComplete="off" />
        </label>
      </div>
      {fail && (
        <p className="mt-3 text-sm text-danger" role="alert">
          {fail}
        </p>
      )}
    </form>
  )
}
