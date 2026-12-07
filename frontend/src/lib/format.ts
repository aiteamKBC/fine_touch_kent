import type { Lang } from './i18n-config'

/** Western digits in both languages (spec §6.6): "EGP 1,250" / "1,250 ج.م." */
export function formatPrice(value: number, lang: Lang, currency = 'EGP'): string {
  return new Intl.NumberFormat(lang === 'ar' ? 'ar-EG' : 'en-EG', {
    style: 'currency',
    currency,
    numberingSystem: 'latn',
    maximumFractionDigits: value % 1 === 0 ? 0 : 2,
  }).format(value)
}

export function formatNumber(value: number, lang: Lang): string {
  return new Intl.NumberFormat(lang === 'ar' ? 'ar-EG' : 'en-EG', {
    numberingSystem: 'latn',
  }).format(value)
}

/** Page <title> pattern (spec §13.1), with the brand in the page's language only. */
export function pageTitle(page?: string, lang?: 'ar' | 'en'): string {
  const current = lang ?? (document.documentElement.lang === 'en' ? 'en' : 'ar')
  const brand = current === 'en' ? 'Kent Fine Touch' : 'كنت فاين تاتش'
  return page ? `${page} | ${brand}` : brand
}

export const cx = (...parts: (string | false | null | undefined)[]) =>
  parts.filter(Boolean).join(' ')
