import { BackButton } from '@/components/layout/BackButton'
import { InquiryForm } from '@/components/sections/InquiryForm'
import { useSettings } from '@/lib/queries'
import { useLang } from '@/lib/useLang'

export default function ContactPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data } = useSettings()
  return (
    <div className="contact-page container-k">
      <BackButton />
      <section className="home-inquiry">
        <div>
          <div className="catalog-heading">
            <h1>{tr('تواصل معنا', 'At your service')}</h1>
            <p>
              {tr(
                'يسعدنا مساعدتكم في اختيار مجموعاتكم أو مناقشة طلب مؤسسي.',
                'We would be delighted to help you choose your collection or discuss a corporate request.',
              )}
            </p>
          </div>
          {data?.site.phone && (
            <p className="my-3">
              <a href={`tel:${data.site.phone}`} dir="ltr">
                {data.site.phone}
              </a>
            </p>
          )}
          {data?.site.public_email && (
            <p className="my-3">
              <a href={`mailto:${data.site.public_email}`}>{data.site.public_email}</a>
            </p>
          )}
          {data?.site.address && <p className="text-fg-muted">{data.site.address}</p>}
        </div>
        <InquiryForm />
      </section>
    </div>
  )
}
