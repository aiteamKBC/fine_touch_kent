import type { Lang } from './i18n-config'
import { useSettings } from './queries'

/** The terms set in Admin → Site settings, with the launch defaults while they load. */
export function useCancelTerms() {
  const { data } = useSettings()
  return {
    hours: data?.site.cancellation?.free_hours ?? 48,
    percent: data?.site.cancellation?.fee_percent ?? 10,
  }
}

/** "7 December 2026 at 4:30 pm" / "7 ديسمبر 2026 في 4:30 م" in the page's language, Western digits (spec §6.6). */
export function formatDateTime(iso: string, lang: Lang): string {
  return new Intl.DateTimeFormat(lang === 'ar' ? 'ar-EG' : 'en-GB', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    numberingSystem: 'latn',
  }).format(new Date(iso))
}
