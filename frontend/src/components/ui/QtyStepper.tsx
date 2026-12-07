import { Minus, Plus } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { MAX_QTY } from '@/stores/cart'

/** − n + quantity control, as in the cart design (1…20). */
export function QtyStepper({
  value,
  onChange,
  label,
  max = MAX_QTY,
}: {
  value: number
  onChange: (qty: number) => void
  label?: string
  max?: number
}) {
  const { t } = useTranslation()
  return (
    <div className="qty-stepper" role="group" aria-label={label ?? t('cart.quantity')}>
      <button
        type="button"
        onClick={() => onChange(Math.max(1, value - 1))}
        disabled={value <= 1}
        aria-label={t('cart.decrease')}
      >
        <Minus size={16} strokeWidth={1.5} />
      </button>
      <output className="num" aria-live="polite">
        {value}
      </output>
      <button
        type="button"
        onClick={() => onChange(Math.min(MAX_QTY, max, value + 1))}
        disabled={value >= Math.min(MAX_QTY, max)}
        aria-label={t('cart.increase')}
      >
        <Plus size={16} strokeWidth={1.5} />
      </button>
    </div>
  )
}
