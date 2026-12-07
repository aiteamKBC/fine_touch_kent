import { BackButton } from '@/components/layout/BackButton'
import { useMutation } from '@tanstack/react-query'
import { Building2, CheckCircle2, Layers, PenLine } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { Button, ButtonLink } from '@/components/ui/Button'
import { SelectField, TextArea, TextField } from '@/components/ui/Field'
import { RequestFiles } from '@/components/ui/RequestFiles'
import { apiPost, ApiError, errorDetail } from '@/lib/api'
import { COUNTRIES } from '@/lib/countries'
import { useCollections, useSettings } from '@/lib/queries'
import { earliestRequestDate, requestPayload } from '@/lib/requestPayload'
import { lp, useLang } from '@/lib/useLang'
import { getUtm } from '@/lib/utm'

function messages(value: unknown): string[] {
  if (typeof value === 'string') return [value]
  if (value && typeof value === 'object') return Object.values(value).flatMap(messages)
  return []
}

export default function CorporatePage() {
  const lang = useLang()
  const { t } = useTranslation()
  const text = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data: collections } = useCollections()
  const { data: settings } = useSettings()
  const hero = settings?.media_slots.CORPORATE_HERO
  const [files, setFiles] = useState<File[]>([])
  const mutation = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiPost<{ reference: string }>('quotes/', requestPayload(data, files), lang),
  })
  const errors =
    mutation.error instanceof ApiError && mutation.error.status === 400
      ? messages(mutation.error.body)
      : []
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const value = (key: string) => String(form.get(key) ?? '').trim()
    mutation.mutate({
      name: value('name'),
      phone: value('phone'),
      email: value('email'),
      organization: value('organization'),
      country: value('country'),
      quantity: Number(value('offices')),
      collection: value('collection') || null,
      message: value('message'),
      request_kind: 'corporate',
      request_details: {
        job_title: value('job_title'),
        city: value('city'),
        offices: Number(value('offices')),
        customization: value('customization'),
        required_date: value('required_date'),
      },
      confidential: form.has('confidential'),
      privacy_consent: form.has('privacy_consent'),
      website: value('website'),
      language: lang,
      page_url: window.location.href.slice(0, 500),
      utm: getUtm(),
    })
  }
  if (mutation.data)
    return (
      <section className="success-panel mt-20" aria-live="polite">
        <BackButton />
        <CheckCircle2 className="mx-auto text-gold-text" size={45} strokeWidth={1} />
        <h1>{text('وصلنا طلبكم', 'Your request has been received')}</h1>
        <p>
          {text(
            'سيقوم فريقنا بمراجعة التفاصيل والتواصل معكم لإعداد العرض المناسب.',
            'Our team will review your requirements and contact you to prepare a tailored proposal.',
          )}
        </p>
        <strong dir="ltr">{mutation.data.reference}</strong>
        <ButtonLink to={lp(lang)}>{text('العودة للرئيسية', 'Back to home')}</ButtonLink>
      </section>
    )
  return (
    <>
      <section className="corporate-photo-hero">
        <img
          src={hero?.renditions.large ?? hero?.src ?? '/images/ref/corporate-hero.webp'}
          alt=""
          width={758}
          height={303}
        />
        <div className="corporate-photo-copy">
          <BackButton />
          <span className="home-hero-rule" aria-hidden="true" />
          <h1>
            {text(
              'تجهيز مكاتب القيادات والمؤسسات',
              'Furnishing the offices of leaders and institutions',
            )}
          </h1>
          <p>
            {text(
              'حلول متكاملة لإعداد المكاتب التنفيذية للجهات الحكومية والشركات.',
              'Complete executive office solutions for government bodies and companies.',
            )}
          </p>
        </div>
      </section>
      <div className="container-k service-signatures">
        <div>
          <Building2 strokeWidth={1} />
          {text('تجهيز المكاتب', 'Office furnishing')}
        </div>
        <div>
          <Layers strokeWidth={1} />
          {text('طلبات بالكميات', 'Volume requests')}
        </div>
        <div>
          <Link
            to={lp(lang, '/personalization')}
            className="flex flex-col items-center gap-3 transition-colors hover:text-gold-text"
          >
            <PenLine strokeWidth={1} />
            {text('تخصيص الاسم والشعار', 'Names & emblems')}
          </Link>
        </div>
      </div>
      <form className="request-form" onSubmit={submit}>
        <section className="form-section">
          <h2 className="form-section-title">
            <span className="num">01</span>
            {text('بيانات الجهة', 'Your organization')}
          </h2>
          <p>
            {text(
              'يرجى تزويدنا بالمعلومات الأساسية عن الجهة لبدء معالجة طلبكم.',
              'Tell us a little about your organization so we can begin preparing your request.',
            )}
          </p>
          <div className="form-grid">
            <TextField
              name="organization"
              label={text('اسم الجهة', 'Organization name')}
              required
              maxLength={200}
              autoComplete="organization"
            />
            <TextField
              name="name"
              label={text('اسم المسؤول للتواصل', 'Contact name')}
              required
              maxLength={120}
              autoComplete="name"
            />
            <TextField
              name="job_title"
              label={text('المسمى الوظيفي', 'Job title')}
              required
              maxLength={120}
              autoComplete="organization-title"
            />
            <TextField
              name="phone"
              label={text('رقم الهاتف', 'Phone number')}
              required
              type="tel"
              dir="ltr"
              maxLength={30}
              autoComplete="tel"
              placeholder="+20 100 000 0000"
            />
            <TextField
              name="email"
              label={text('البريد الإلكتروني', 'Email address')}
              required
              type="email"
              dir="ltr"
              maxLength={254}
              autoComplete="email"
            />
            <SelectField
              name="country"
              label={text('الدولة', 'Country')}
              required
              defaultValue="EG"
              options={COUNTRIES.map((country) => ({
                value: country,
                label: t(`countries.${country}`),
              }))}
            />
            <div className="full">
              <TextField
                name="city"
                label={text('المدينة / المحافظة', 'City / region')}
                required
                maxLength={120}
                autoComplete="address-level2"
              />
            </div>
          </div>
        </section>
        <section className="form-section">
          <h2 className="form-section-title">
            <span className="num">02</span>
            {text('تفاصيل التجهيز', 'The details')}
          </h2>
          <p>
            {text(
              'يرجى توضيح متطلبات التجهيز للمساعدة في إعداد العرض المناسب.',
              'Share your requirements to help us create the right proposal.',
            )}
          </p>
          <div className="form-grid">
            <TextField
              name="offices"
              label={text('عدد المكاتب', 'Number of desks')}
              required
              type="number"
              inputMode="numeric"
              min={1}
              max={100000}
              step={1}
            />
            <SelectField
              name="collection"
              label={text('المجموعة المطلوبة', 'Preferred collection')}
              optional
              options={[
                { value: '', label: text('اختر مجموعة', 'Choose a collection') },
                ...(collections ?? []).map((collection) => ({
                  value: collection.slug,
                  label: collection.name,
                })),
              ]}
            />
            <fieldset className="full">
              <legend className="mb-4 text-sm">{text('نوع التخصيص', 'Personalization')}</legend>
              <div className="flex flex-wrap gap-x-8 gap-y-3">
                {[
                  ['name', 'الاسم', 'Name'],
                  ['logo', 'الشعار', 'Logo'],
                  ['emblem', 'الشعار الرسمي', 'Official emblem'],
                  ['none', 'بدون تخصيص', 'No personalization'],
                ].map(([value, ar, en]) => (
                  <label key={value} className="flex items-center gap-2 text-sm">
                    <input
                      type="radio"
                      name="customization"
                      value={value}
                      defaultChecked={value === 'none'}
                      className="accent-[var(--btn-primary-bg)]"
                    />
                    {text(ar, en)}
                  </label>
                ))}
              </div>
            </fieldset>
            <TextField
              name="required_date"
              label={text('التاريخ المطلوب', 'Preferred date')}
              type="date"
              required
              min={earliestRequestDate()}
              hint={text(
                'بعد ٧ أيام على الأقل. يتم تأكيد الموعد بعد مراجعة الطلب.',
                'At least 7 days from today. Timing is confirmed after review.',
              )}
            />
            <div className="full">
              <TextArea
                name="message"
                label={text('ملاحظات إضافية', 'Additional notes')}
                optional
                maxLength={3000}
                placeholder={text(
                  'أضف أي تفاصيل أو متطلبات خاصة…',
                  'Any additional details or special requirements…',
                )}
              />
            </div>
          </div>
        </section>
        <section className="form-section">
          <h2 className="form-section-title">
            <span className="num">03</span>
            {text('الملفات والخصوصية', 'Files & privacy')}
          </h2>
          <p>
            {text(
              'يمكنكم إرفاق ملفات الشعار أو الهوية الخاصة بجهتكم.',
              'Attach your organization’s logo or identity files.',
            )}
          </p>
          <RequestFiles files={files} onChange={setFiles} />
          <label className="check-row">
            <input type="checkbox" name="confidential" />
            <span>
              {text('طلب سري (اختياري)', 'Confidential request (optional)')}
              <small className="mt-1 block text-fg-muted">
                {text(
                  'يقتصر الاطلاع على الإدارة المخولة.',
                  'Visible only to authorized administrators.',
                )}
              </small>
            </span>
          </label>
          <label className="check-row">
            <input type="checkbox" name="privacy_consent" required />
            <span>
              {text(
                'أوافق على استخدام بياناتي وملفاتي للتواصل معي وإعداد العرض الخاص بهذا الطلب.',
                'I agree to my details and files being used to contact me and prepare a proposal for this request.',
              )}{' '}
              *
            </span>
          </label>
        </section>
        <div aria-hidden="true" className="absolute -start-[9999px] h-px w-px overflow-hidden">
          <label>
            Website
            <input name="website" tabIndex={-1} autoComplete="off" />
          </label>
        </div>
        {mutation.isError && (
          <div role="alert" className="my-5 text-sm text-danger">
            {errors.length ? (
              <ul>
                {errors.map((error, index) => (
                  <li key={index}>{error}</li>
                ))}
              </ul>
            ) : (
              (errorDetail(mutation.error) ??
              text(
                'تعذّر إرسال الطلب. يرجى المحاولة مرة أخرى.',
                'We could not send your request. Please try again.',
              ))
            )}
          </div>
        )}
        <Button type="submit" className="mt-7 w-full sm:w-auto" disabled={mutation.isPending}>
          {mutation.isPending
            ? text('جارٍ الإرسال…', 'Sending…')
            : text('إرسال الطلب المؤسسي', 'Send corporate request')}
        </Button>
      </form>
    </>
  )
}
