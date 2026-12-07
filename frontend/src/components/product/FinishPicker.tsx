import { useTranslation } from 'react-i18next'
import { SwatchButton } from '@/components/ui/Swatch'
import type { Finish } from '@/lib/types'

export function FinishPicker({
  finishes,
  value,
  onChange,
}: {
  finishes: Finish[]
  value: string | null
  onChange: (slug: string) => void
}) {
  const { t } = useTranslation()
  if (finishes.length === 0) return null
  const selected = finishes.find((f) => f.slug === value) ?? finishes[0]
  return (
    <fieldset>
      <legend className="text-sm text-fg-muted">
        {t('product.finish')}: <span className="text-fg">{selected.name}</span>
      </legend>
      <div className="-ms-1.5 mt-2 flex flex-wrap gap-1">
        {finishes.map((f) => (
          <SwatchButton
            key={f.slug}
            finish={f}
            selected={f.slug === selected.slug}
            onSelect={() => onChange(f.slug)}
          />
        ))}
      </div>
    </fieldset>
  )
}
