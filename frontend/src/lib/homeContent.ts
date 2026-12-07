import { useSettings } from './queries'
import { lp, useLang } from './useLang'

export function useHomeContent() {
  const { data } = useSettings()
  const lang = useLang()
  const blocks = data?.home?.sections ?? []
  const block = (key: string) => blocks.find((b) => b.key === key)
  const text = (
    key: string,
    field: 'title' | 'subtitle' | 'eyebrow' | 'button_text' | 'secondary_text',
    fallback: string,
  ) => block(key)?.[field] || fallback
  const url = (value: string | undefined, fallback: string) => {
    if (!value) return fallback
    if (value.startsWith('https://') || value.startsWith('#')) return value
    if (!value.startsWith('/') || value.startsWith('//') || value.includes('\\')) return fallback
    return /^\/(ar|en)(\/|$)/.test(value) ? value : lp(lang, value)
  }
  return { block, text, url }
}
