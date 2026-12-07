import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation } from '@tanstack/react-query'
import { CheckCircle2, Send } from 'lucide-react'
import { useEffect, useId, useMemo } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { useTranslation } from 'react-i18next'
import { z } from 'zod'
import { Button, ButtonAnchor } from '@/components/ui/Button'
import { SelectField, TextArea, TextField } from '@/components/ui/Field'
import { Modal } from '@/components/ui/Modal'
import { WhatsappIcon } from '@/components/ui/Icons'
import { apiPost, fieldErrors, formErrorMessage } from '@/lib/api'
import { COUNTRIES } from '@/lib/countries'
import { requestPayload } from '@/lib/requestPayload'
import { useSettings } from '@/lib/queries'
import { useLang } from '@/lib/useLang'
import { getUtm } from '@/lib/utm'
import { whatsappLink } from '@/lib/whatsapp'
import { useQuote } from '@/stores/quote'

const PHONE = /^\+?[0-9][0-9\s\-().]{6,24}$/

function useSchema(requireConsent: boolean) {
  const { t } = useTranslation()
  return useMemo(
    () =>
      z
        .object({
          name: z.string().trim().min(1, t('form.required')).max(120, t('form.tooLong')),
          phone: z
            .string()
            .trim()
            .min(1, t('form.required'))
            .refine(
              (v) =>
                PHONE.test(v) &&
                v.replace(/\D/g, '').length >= 7 &&
                v.replace(/\D/g, '').length <= 15,
              t('form.invalidPhone'),
            ),
          email: z.union([z.literal(''), z.email(t('form.invalidEmail'))]),
          organization: z.string().max(200, t('form.tooLong')),
          country: z.enum(COUNTRIES),
          quantity: z
            .string()
            .refine(
              (v) => v === '' || (/^\d+$/.test(v) && Number(v) >= 1 && Number(v) <= 100000),
              t('form.invalidQuantity'),
            ),
          message: z.string().max(3000, t('form.tooLong')),
          website: z.string(), // honeypot
          privacy_consent: z.boolean(),
        })
        .refine((values) => !requireConsent || values.privacy_consent, {
          path: ['privacy_consent'],
          message: t('form.required'),
        }),
    [t, requireConsent],
  )
}

type Values = z.infer<ReturnType<typeof useSchema>>
const FIELDS: (keyof Values)[] = [
  'name',
  'phone',
  'email',
  'organization',
  'country',
  'quantity',
  'message',
  'privacy_consent',
]

/** Site-wide quote request (spec §9.4). Opened from any page via useQuote().openQuote(context). */
export default function QuoteModal() {
  const { open, context, closeQuote } = useQuote()
  const { t } = useTranslation()
  const lang = useLang()
  const formId = useId()
  const schema = useSchema(Boolean(context.requestKind))
  const { data: settings } = useSettings()

  const form = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: '',
      phone: '',
      email: '',
      organization: '',
      country: 'EG',
      quantity: '',
      message: '',
      website: '',
      privacy_consent: false,
    },
  })
  const { register, handleSubmit, setError, reset, formState } = form
  const selectedCountry = useWatch({ control: form.control, name: 'country' })

  const mutation = useMutation({
    mutationFn: (values: Values) =>
      apiPost<{ reference: string }>(
        'quotes/',
        requestPayload(
          {
            ...values,
            quantity: values.quantity ? Number(values.quantity) : null,
            product: context.product?.slug ?? null,
            collection: context.collection?.slug ?? null,
            finish: context.finish?.slug ?? null,
            page_url: window.location.href.slice(0, 500),
            language: lang,
            utm: getUtm(),
            request_kind: context.requestKind ?? 'quote',
            request_details: context.requestDetails ?? {},
          },
          context.files,
        ),
        lang,
      ),
    onError: (error) => {
      const errors = fieldErrors(error)
      for (const [field, message] of Object.entries(errors)) {
        if ((FIELDS as string[]).includes(field)) setError(field as keyof Values, { message })
      }
    },
  })

  // Fresh form each time the modal opens.
  useEffect(() => {
    if (open) {
      mutation.reset()
      reset()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  const subject = [context.product?.name ?? context.collection?.name, context.finish?.name]
    .filter(Boolean)
    .join(' · ')
  const reference = mutation.data?.reference
  const formError = mutation.isError
    ? formErrorMessage(mutation.error, FIELDS, t('quote.errorGeneric'))
    : undefined
  const followUp = reference
    ? whatsappLink(settings?.site.whatsapp, t('quote.whatsappText', { ref: reference }))
    : null
  const err = (name: keyof Values) => formState.errors[name]?.message

  return (
    <Modal
      open={open}
      onClose={closeQuote}
      title={reference ? t('success.title') : t('quote.title')}
      description={reference ? undefined : t('quote.intro')}
      footer={
        reference ? (
          <div className="kent-modal-actions">
            <Button variant="primary" onClick={closeQuote} data-autofocus>
              {t('cta.close')}
            </Button>
            {followUp && (
              <ButtonAnchor
                href={followUp}
                target="_blank"
                rel="noopener noreferrer"
                variant="secondary"
              >
                <WhatsappIcon size={18} />
                {t('quote.whatsappFollowUp')}
              </ButtonAnchor>
            )}
          </div>
        ) : (
          <>
            <div className="kent-modal-actions">
              <Button type="submit" form={formId} disabled={mutation.isPending}>
                <Send size={20} strokeWidth={1.5} aria-hidden="true" />
                {mutation.isPending
                  ? t('cta.sending')
                  : lang === 'ar'
                    ? 'إرسال طلب عرض السعر'
                    : 'Send quote request'}
              </Button>
              <Button type="button" variant="secondary" onClick={closeQuote}>
                {lang === 'ar' ? 'إلغاء' : 'Cancel'}
              </Button>
            </div>
            <p className="kent-modal-note">
              {lang === 'ar' ? (
                <>
                  الحقول المميزة بـ <span className="text-gold-text">*</span> مطلوبة
                </>
              ) : (
                <>
                  Fields marked <span className="text-gold-text">*</span> are required
                </>
              )}
            </p>
          </>
        )
      }
    >
      {reference ? (
        <div aria-live="polite" className="pt-2">
          <CheckCircle2 size={40} strokeWidth={1} className="mb-5 text-gold" aria-hidden="true" />
          <p className="num t-h2 text-gold-text">
            <bdi dir="ltr">{reference}</bdi>
          </p>
          <p className="mt-4 text-fg-muted">{t('success.next')}</p>
        </div>
      ) : (
        <form id={formId} noValidate onSubmit={handleSubmit((v) => mutation.mutate(v))}>
          {subject && (
            <p className="mb-6 border-s-2 border-gold ps-4 text-sm">
              <span className="text-fg-muted">{t('quote.about')}: </span>
              {subject}
            </p>
          )}
          <div className="grid gap-x-10 gap-y-5 sm:grid-cols-2">
            <TextField
              label={t('quote.name')}
              autoComplete="name"
              error={err('name')}
              {...register('name')}
            />
            <TextField
              label={t('quote.phone')}
              type="tel"
              inputMode="tel"
              dir="ltr"
              autoComplete="tel"
              placeholder="+20 100 000 0000"
              error={err('phone')}
              className="num text-start rtl:text-end"
              {...register('phone')}
            />
            <TextField
              label={t('quote.email')}
              type="email"
              dir="ltr"
              autoComplete="email"
              optional
              error={err('email')}
              className="rtl:text-end"
              {...register('email')}
            />
            <TextField
              label={t('quote.organization')}
              autoComplete="organization"
              optional
              error={err('organization')}
              {...register('organization')}
            />
            <SelectField
              label={t('quote.country')}
              value={selectedCountry}
              error={err('country')}
              options={COUNTRIES.map((c) => ({ value: c, label: t(`countries.${c}`) }))}
              {...register('country')}
            />
            <TextField
              label={t('quote.quantity')}
              inputMode="numeric"
              optional
              error={err('quantity')}
              className="num"
              {...register('quantity')}
            />
            <div className="sm:col-span-2">
              <TextArea
                label={t('quote.message')}
                optional
                error={err('message')}
                {...register('message')}
              />
            </div>
          </div>
          {/* Honeypot: hidden from people and assistive tech, tempting to bots. */}
          {context.requestKind && (
            <div className="mt-5">
              <label className="check-row">
                <input type="checkbox" {...register('privacy_consent')} />
                <span>
                  {lang === 'ar'
                    ? 'أوافق على استخدام بياناتي وملفاتي للتواصل معي وإعداد طلب التخصيص.'
                    : 'I agree to my details and files being used to contact me and prepare my customization request.'}
                </span>
              </label>
              {err('privacy_consent') && (
                <p role="alert" className="text-sm text-danger">
                  {err('privacy_consent')}
                </p>
              )}
              <p className="text-xs text-fg-muted">
                {lang === 'ar'
                  ? 'معاينة النص إرشادية. يتم اعتماد التصميم النهائي قبل التنفيذ.'
                  : 'The text preview is indicative. Final artwork is approved before production.'}
              </p>
            </div>
          )}
          <div aria-hidden="true" className="absolute -start-[9999px] h-px w-px overflow-hidden">
            <label>
              {t('quote.honeypot')}
              <input tabIndex={-1} autoComplete="off" {...register('website')} />
            </label>
          </div>
          <div aria-live="assertive" className="mt-4 text-sm text-danger empty:hidden">
            {formError}
          </div>
        </form>
      )}
    </Modal>
  )
}
