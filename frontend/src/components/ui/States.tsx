import { useTranslation } from 'react-i18next'
import { Button } from './Button'

export function ErrorState({ onRetry }: { onRetry?: () => void }) {
  const { t } = useTranslation()
  return (
    <div role="alert" className="flex flex-col items-start gap-4 border-y border-line py-10">
      <p className="t-h3">{t('state.error')}</p>
      <p className="text-fg-muted">{t('state.errorBody')}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          {t('cta.retry')}
        </Button>
      )}
    </div>
  )
}

export function TileSkeleton({ count = 6 }: { count?: number }) {
  return (
    <>
      {Array.from({ length: count }, (_, i) => (
        <li key={i} aria-hidden="true">
          <div className="tile aspect-square animate-pulse opacity-60" />
          <div className="mx-auto mt-4 h-4 w-1/2 rounded bg-surface-2" />
        </li>
      ))}
    </>
  )
}
