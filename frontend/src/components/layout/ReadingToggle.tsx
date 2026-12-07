import { useEffect, useState } from 'react'
import { useLang } from '@/lib/useLang'

/** Optional larger reading size, independently of the selected colour theme. */
export function ReadingToggle() {
  const lang = useLang()
  const [large, setLarge] = useState(() => {
    try {
      return localStorage.getItem('kent-large-reading') === 'true'
    } catch {
      return false
    }
  })
  useEffect(() => {
    document.documentElement.classList.toggle('kent-large-reading', large)
    try {
      localStorage.setItem('kent-large-reading', String(large))
    } catch {
      /* Storage can be disabled. */
    }
  }, [large])
  return (
    <button
      type="button"
      className="reading-toggle"
      aria-pressed={large}
      onClick={() => setLarge((value) => !value)}
    >
      {lang === 'ar' ? 'قراءة أوضح' : 'Larger text'}
    </button>
  )
}
