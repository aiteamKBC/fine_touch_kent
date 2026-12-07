export const LANGS = ['ar', 'en'] as const
export type Lang = (typeof LANGS)[number]
export const DEFAULT_LANG: Lang = 'ar'

export const isLang = (value: string | undefined): value is Lang =>
  value !== undefined && (LANGS as readonly string[]).includes(value)

export const dirFor = (lang: Lang) => (lang === 'ar' ? 'rtl' : 'ltr')

/**
 * Arabic is the default, regardless of browser language. Remember only an explicit choice.
 */
export function preferredLang(): Lang {
  const stored = document.cookie.match(/(?:^|;\s*)lang=(ar|en)(?:;|$)/)?.[1]
  if (isLang(stored)) return stored
  return DEFAULT_LANG
}
