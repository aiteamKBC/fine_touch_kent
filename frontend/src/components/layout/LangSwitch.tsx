import { Link, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useLang } from '@/lib/useLang'

/**
 * The same page in the other language, remembered in the `lang` cookie. It names only the
 * other language, in that language (“English” / «العربية»), so a visitor who reads only that
 * language can find it: the one word of the other language a page shows, by design.
 */
export function LangSwitch({ className = '' }: { className?: string }) {
  const lang = useLang()
  const { pathname, search, hash } = useLocation()
  const { t } = useTranslation()
  const other = lang === 'ar' ? 'en' : 'ar'
  const to = pathname.replace(/^\/(ar|en)(?=\/|$)/, `/${other}`) + search + hash
  return (
    <Link
      to={to}
      // The same page in the other language, not a new step: Back leaves the page itself.
      replace
      lang={other}
      hrefLang={other}
      aria-label={t('lang.switchLabel')}
      onClick={() => {
        document.cookie = `lang=${other}; Path=/; Max-Age=${60 * 60 * 24 * 365}; SameSite=Lax`
      }}
      className={`flex h-11 min-w-11 items-center justify-center gap-1 px-2 text-sm font-medium text-fg hover:text-gold-text ${className}`}
    >
      <span>{other === 'en' ? 'English' : 'العربية'}</span>
    </Link>
  )
}
