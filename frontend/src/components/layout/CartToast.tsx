import { CircleCheck, Trash2 } from 'lucide-react'
import { useEffect } from 'react'
import { useLang } from '@/lib/useLang'
import { useCart } from '@/stores/cart'

/** A short note under the header when something is added to or removed from the cart. */
export function CartToast() {
  const lang = useLang()
  const notice = useCart((s) => s.notice)
  const clear = useCart((s) => s.clearNotice)

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(clear, 1600)
    return () => window.clearTimeout(timer)
  }, [notice, clear])

  const added = notice?.kind === 'added'
  const Icon = added ? CircleCheck : Trash2
  return (
    // The live region stays mounted so screen readers announce each note.
    <div className="cart-toast-region" role="status" aria-live="polite">
      {notice && (
        <p key={notice.id} className="cart-toast">
          <Icon size={18} strokeWidth={1.6} aria-hidden="true" />
          <span>
            {added
              ? lang === 'ar'
                ? 'أُضيفت إلى السلة'
                : 'Added to cart'
              : lang === 'ar'
                ? 'أُزيلت من السلة'
                : 'Removed from cart'}
            : <strong>{notice.name}</strong>
          </span>
        </p>
      )}
    </div>
  )
}
