import { useMutation } from '@tanstack/react-query'
import { Button } from '@/components/ui/Button'
import { TextField, TextArea, SelectField } from '@/components/ui/Field'
import { apiPost, ApiError, errorDetail } from '@/lib/api'
import { useLang } from '@/lib/useLang'
import { getUtm } from '@/lib/utm'
import { COUNTRIES } from '@/lib/countries'
import { useTranslation } from 'react-i18next'

export function InquiryForm() {
  const lang = useLang()
  const { t } = useTranslation()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const mutation = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiPost<{ reference: string }>('quotes/', data, lang),
  })
  if (mutation.data)
    return (
      <div className="inquiry-success" role="status">
        <h3>{tr('شكرًا لتواصلكم', 'Thank you for your enquiry')}</h3>
        <p>
          {tr(
            'وصلنا طلبكم وسنتواصل معكم لمناقشة التفاصيل.',
            'We have received your request and will contact you to discuss the details.',
          )}
        </p>
        <strong dir="ltr">{mutation.data.reference}</strong>
      </div>
    )
  const validation =
    mutation.error instanceof ApiError && mutation.error.status === 400
      ? Object.values(mutation.error.body as Record<string, unknown>)
          .flat()
          .filter((value) => typeof value === 'string')
          .join(' · ')
      : ''
  return (
    <form
      className="inquiry-form"
      onSubmit={(event) => {
        event.preventDefault()
        const form = new FormData(event.currentTarget)
        mutation.mutate({
          name: String(form.get('name') ?? '').trim(),
          email: form.get('email'),
          phone: form.get('phone'),
          message: form.get('message'),
          country: form.get('country'),
          website: form.get('website'),
          language: lang,
          page_url: window.location.href.slice(0, 500),
          utm: getUtm(),
        })
      }}
    >
      <div className="form-grid">
        <TextField
          name="name"
          label={tr('الاسم', 'Name')}
          autoComplete="name"
          maxLength={120}
          required
        />
        <TextField
          name="email"
          label={tr('البريد الإلكتروني', 'Email')}
          type="email"
          autoComplete="email"
          required
        />
        <TextField
          name="phone"
          label={tr('رقم الهاتف', 'Phone')}
          type="tel"
          autoComplete="tel"
          dir="ltr"
          required
        />
        <SelectField
          name="country"
          label={tr('الدولة', 'Country')}
          defaultValue="EG"
          options={COUNTRIES.map((country) => ({
            value: country,
            label: t(`countries.${country}`),
          }))}
        />
        <div className="full">
          <TextArea
            name="message"
            label={tr('رسالتك', 'Your message')}
            maxLength={3000}
            rows={2}
            required
          />
        </div>
      </div>
      <div className="absolute -start-[9999px]" aria-hidden="true">
        <label>
          Website
          <input name="website" tabIndex={-1} autoComplete="off" />
        </label>
      </div>
      {mutation.isError && (
        <p className="my-3 text-sm text-danger" role="alert">
          {validation ||
            errorDetail(mutation.error) ||
            tr('تعذر إرسال الطلب. يرجى المحاولة مرة أخرى.', 'Unable to send. Please try again.')}
        </p>
      )}
      <Button className="mt-4" type="submit" disabled={mutation.isPending}>
        {mutation.isPending ? tr('جارٍ الإرسال…', 'Sending…') : tr('إرسال', 'Send enquiry')}
      </Button>
    </form>
  )
}
