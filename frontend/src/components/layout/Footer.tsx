import { Link } from 'react-router-dom'
import { FacebookIcon, InstagramIcon, LinkedinIcon } from '@/components/ui/Icons'
import { useHomeContent } from '@/lib/homeContent'
import { useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'
import { Wordmark } from './Wordmark'
import '@/styles/footer-final.css'

/**
 * Compact dark footer from the client's reference, in both site themes: brand, three link
 * columns, language and social on one row, then terms and copyright.
 */
export function Footer() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const openQuote = useQuote((s) => s.openQuote)
  const { data: settings } = useSettings()
  const { block, url } = useHomeContent()
  const content = block('footer')
  const social = settings?.site.social
  const socials = [
    { href: social?.instagram, label: tr('إنستجرام', 'Instagram'), Icon: InstagramIcon },
    { href: social?.facebook, label: tr('فيسبوك', 'Facebook'), Icon: FacebookIcon },
    { href: social?.linkedin, label: tr('لينكد إن', 'LinkedIn'), Icon: LinkedinIcon },
  ]
  const customLegal = content?.items.filter((item) => item.group === 'legal' && item.visible)
  const legal = customLegal?.length
    ? customLegal.map((item) => ({
        label: item.title,
        to: url(item.url, lp(lang, '/legal/terms')),
      }))
    : [{ label: tr('شروط الاستخدام', 'Terms of use'), to: lp(lang, '/legal/terms') }]
  const contact = content?.items.find((item) => item.group === 'contact' && item.visible)
  const columns = [
    {
      title: tr('اكتشف كنت', 'Discover Kent'),
      links: [
        { label: tr('الأطقم والمجموعات', 'Sets & collections'), to: lp(lang, '/sets') },
        { label: tr('حسب القطعة', 'By piece'), to: lp(lang, '/products') },
        { label: tr('عن كنت', 'About Kent'), to: lp(lang, '/about') },
      ],
    },
    {
      title: tr('خدماتنا', 'Our services'),
      links: [
        {
          label: tr('تخصيص الاسم والشعار', 'Name & logo personalization'),
          to: lp(lang, '/personalization'),
        },
        { label: tr('طلبات بالكميات', 'Bulk orders'), to: lp(lang, '/corporate') },
        { label: tr('تجهيز المكاتب', 'Office fit-out'), to: lp(lang, '/corporate') },
      ],
    },
  ]

  if (content?.visible === false) return null
  return (
    <footer className="kent-foot">
      <div className="kent-foot-inner">
        <div className="kent-foot-main">
          <div className="kent-foot-brand">
            {content?.image ? (
              <Link to={lp(lang)} className="kent-foot-logo">
                <img src={content.image} alt={tr('كنت فاين تاتش', 'Kent Fine Touch')} />
              </Link>
            ) : (
              <Wordmark variant="dark" height={60} className="kent-foot-logo" />
            )}
            <p>
              {content?.subtitle ||
                tr(
                  'إكسسوارات مكتبية فاخرة تجمع بين الخشب والجلد والتفاصيل الراقية.',
                  'Luxury desk accessories bringing together wood, leather and refined details.',
                )}
            </p>
          </div>

          {columns.map((col) => (
            <nav key={col.title} className="kent-foot-col" aria-label={col.title}>
              <h2>{col.title}</h2>
              <ul>
                {col.links.map((l) => (
                  <li key={l.label}>
                    <Link to={l.to}>{l.label}</Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}

          <nav className="kent-foot-col" aria-label={tr('تواصل معنا', 'Contact us')}>
            <h2>{contact?.title || content?.title || tr('تواصل معنا', 'Contact us')}</h2>
            <ul>
              <li>
                <Link to={url(contact?.url, lp(lang, '/contact'))}>
                  {tr('تواصل معنا', 'Contact us')}
                </Link>
              </li>
              <li>
                <button type="button" onClick={() => openQuote({ source: 'footer' })}>
                  {tr('اطلب عرض سعر', 'Request a quote')}
                </button>
              </li>
            </ul>
          </nav>

          <div className="kent-foot-tools">
            <ul
              className="kent-foot-social"
              dir="ltr"
              aria-label={tr('حسابات التواصل الاجتماعي', 'Social accounts')}
            >
              {socials.map(({ href, label, Icon }) => (
                <li key={label}>
                  {href ? (
                    <a
                      href={href}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`${label} — ${tr('يفتح في نافذة جديدة', 'opens in a new tab')}`}
                    >
                      <Icon size={18} />
                    </a>
                  ) : (
                    <span
                      className="kent-foot-social-off"
                      role="img"
                      aria-label={`${label} — ${tr('غير متاح حاليًا', 'Currently unavailable')}`}
                      title={tr('غير متاح حاليًا', 'Currently unavailable')}
                    >
                      <Icon size={18} />
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="kent-foot-bottom">
          <ul>
            {legal.map((item) => (
              <li key={item.to + item.label}>
                <Link to={item.to}>{item.label}</Link>
              </li>
            ))}
          </ul>
          <p>
            {lang === 'ar'
              ? `© ${new Date().getFullYear()} كنت فاين تاتش`
              : `© ${new Date().getFullYear()} Kent Fine Touch`}
          </p>
        </div>
      </div>
    </footer>
  )
}
