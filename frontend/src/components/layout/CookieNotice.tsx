import { useTranslation } from 'react-i18next'
import { Button } from '@/components/ui/Button'
import { useConsent } from '@/stores/consent'

/** Minimal consent bar (spec §8). Analytics load only after "Accept" (Phase 7). */
export function CookieNotice() {
  const { t } = useTranslation()
  const { consent, choose } = useConsent()
  if (consent) return null
  return (
    <div
      role="region"
      aria-label={t('cookie.label')}
      className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface"
    >
      <div className="container-k flex flex-wrap items-center justify-between gap-4 py-4 pe-36 text-sm sm:pe-64">
        <p className="text-fg-muted">{t('cookie.text')}</p>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => choose('necessary')}>
            {t('cookie.necessary')}
          </Button>
          <Button onClick={() => choose('all')}>{t('cookie.accept')}</Button>
        </div>
      </div>
    </div>
  )
}
