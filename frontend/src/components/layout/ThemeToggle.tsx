import { Moon, Sun } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useTheme } from '@/stores/theme'

export function ThemeToggle({ className = '' }: { className?: string }) {
  const { theme, toggle } = useTheme()
  const { t } = useTranslation()
  const next = theme === 'dark' ? t('theme.light') : t('theme.dark')
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={next}
      title={next}
      className={`grid h-11 w-11 place-items-center text-fg hover:text-gold-text ${className}`}
    >
      {/* As in the designs: the icon shows the current theme. */}
      {theme === 'dark' ? (
        <Moon size={19} strokeWidth={1.4} />
      ) : (
        <Sun size={20} strokeWidth={1.4} className="text-gold" />
      )}
    </button>
  )
}
