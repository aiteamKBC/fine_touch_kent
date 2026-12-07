import { lineKey, useCart, type CartLine } from '@/stores/cart'

/**
 * Add-to-cart buttons that turn into “remove from cart” once that exact line (product, finish,
 * personalization) is in the cart. Pass null when the item cannot be bought.
 */
export function useCartToggle(line: Omit<CartLine, 'key' | 'qty'> | null) {
  const key = line ? lineKey(line) : null
  const inCart = useCart((s) => (key ? s.lines.some((l) => l.key === key) : false))
  const add = useCart((s) => s.add)
  const remove = useCart((s) => s.remove)
  const toggle = (qty = 1) => {
    if (!line || !key) return
    if (inCart) remove(key)
    else add(line, qty)
  }
  return { inCart, toggle }
}
