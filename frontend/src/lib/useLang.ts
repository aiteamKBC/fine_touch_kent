import { useParams } from 'react-router-dom'
import { DEFAULT_LANG, isLang, type Lang } from './i18n-config'

/** The language from the route prefix (/ar/…, /en/…). */
export function useLang(): Lang {
  const { lang } = useParams()
  return isLang(lang) ? lang : DEFAULT_LANG
}

/** Build a language-prefixed path: lp('en', '/products') → '/en/products'. */
export function lp(lang: Lang, path = ''): string {
  return `/${lang}${path === '/' ? '' : path}`
}
