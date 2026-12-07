import { useTranslation } from 'react-i18next'
import { useLocation } from 'react-router-dom'
import { useSettings } from '@/lib/queries'
import { whatsappLink } from '@/lib/whatsapp'
import { useLang } from '@/lib/useLang'

/** The WhatsApp mark in its own colours: a green bubble with a white handset. */
function WhatsappMark() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M4 20l1.3-3.9A8 8 0 1 1 8 19z"
        fill="#25D366"
        stroke="#25D366"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <path
        d="M9.2 8.6c.2-.4.4-.4.7-.4h.5c.2 0 .4.1.5.4l.7 1.6c.1.2 0 .5-.1.6l-.5.6c.6 1.1 1.5 2 2.6 2.6l.6-.5c.2-.1.4-.2.6-.1l1.6.7c.3.1.4.3.4.5v.5c0 .3 0 .5-.4.7-.5.3-1.2.4-1.9.2a8 8 0 0 1-5.1-5.1c-.2-.7-.1-1.4.2-1.9Z"
        fill="#fff"
      />
    </svg>
  )
}

/** Shares the floating contact dock with Ask Kent; uses the configured business number. */
export function WhatsAppFab() {
  const { t } = useTranslation()
  const { data } = useSettings()
  const lang = useLang()
  useLocation() // re-render on navigation so the prefilled URL stays current
  const href = whatsappLink(data?.site.whatsapp, `${document.title}\n${window.location.href}`)
  if (!href) {
    const unavailable = lang === 'ar' ? 'واتساب — سيتم تفعيله قريبًا' : 'WhatsApp — coming soon'
    return (
      <button
        type="button"
        className="ka-launcher whatsapp-fab"
        disabled
        title={unavailable}
        aria-label={unavailable}
      >
        <WhatsappMark />
      </button>
    )
  }
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={t('whatsapp.fab')}
      title={t('whatsapp.fab')}
      className="ka-launcher whatsapp-fab"
    >
      <WhatsappMark />
    </a>
  )
}
