import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

/**
 * Cart (spec §9.9): Egypt only, small purchasable items. Prices here are for display;
 * the server recalculates every price and fee when the order is placed.
 */
export type CartLine = {
  key: string
  slug: string
  name: string
  collection: string
  finish: { slug: string; name: string; hex: string } | null
  image: string | null
  unitPrice: number
  qty: number
  personalization?: {
    line1: string
    line2: string
    style: string
    base_finish: string
    engraving: string
  }
}

export const MAX_QTY = 20

/** A short “added / removed” note shown for a moment instead of opening the drawer. */
export type CartNotice = { id: number; kind: 'added' | 'removed'; name: string }

type CartState = {
  lines: CartLine[]
  drawerOpen: boolean
  notice: CartNotice | null
  /** Adds a line (or more of it) and shows a short note; `silent` skips the note. */
  add: (line: Omit<CartLine, 'key' | 'qty'>, qty?: number, options?: { silent?: boolean }) => void
  setQty: (key: string, qty: number) => void
  remove: (key: string) => void
  clearNotice: () => void
  clear: () => void
  openDrawer: () => void
  closeDrawer: () => void
}

export const lineKey = (line: Omit<CartLine, 'key' | 'qty'>) =>
  `${line.slug}::${line.finish?.slug ?? ''}${line.personalization ? `::${JSON.stringify(line.personalization)}` : ''}`
const clamp = (qty: number) => Math.max(1, Math.min(MAX_QTY, Math.round(qty) || 1))

export const useCart = create<CartState>()(
  persist(
    (set) => ({
      lines: [],
      drawerOpen: false,
      notice: null,
      add: (line, qty = 1, options) =>
        set((s) => {
          const key = lineKey(line)
          const existing = s.lines.find((l) => l.key === key)
          const lines = existing
            ? s.lines.map((l) => (l.key === key ? { ...l, ...line, qty: clamp(l.qty + qty) } : l))
            : [...s.lines, { ...line, key, qty: clamp(qty) }]
          const notice: CartNotice = { id: Date.now(), kind: 'added', name: line.name }
          return options?.silent ? { lines } : { lines, notice }
        }),
      setQty: (key, qty) =>
        set((s) => ({
          lines: s.lines.map((l) => (l.key === key ? { ...l, qty: clamp(qty) } : l)),
        })),
      remove: (key) =>
        set((s) => {
          const gone = s.lines.find((l) => l.key === key)
          return {
            lines: s.lines.filter((l) => l.key !== key),
            notice: gone ? { id: Date.now(), kind: 'removed', name: gone.name } : s.notice,
          }
        }),
      clearNotice: () => set({ notice: null }),
      clear: () => set({ lines: [] }),
      openDrawer: () => set({ drawerOpen: true }),
      closeDrawer: () => set({ drawerOpen: false }),
    }),
    {
      name: 'kent-cart',
      storage: createJSONStorage(() => localStorage),
      partialize: (s) => ({ lines: s.lines }),
    },
  ),
)

export const cartCount = (lines: CartLine[]) => lines.reduce((n, l) => n + l.qty, 0)
export const cartSubtotal = (lines: CartLine[]) =>
  lines.reduce((sum, l) => sum + l.unitPrice * l.qty, 0)
