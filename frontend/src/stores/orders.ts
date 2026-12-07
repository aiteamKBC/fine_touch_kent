import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

/**
 * Orders opened on this browser (“طلباتي” on the order page, design 23). There are no
 * customer accounts: each entry is the order's signed status link, kept in localStorage.
 */
export type RememberedOrder = { reference: string; token: string; total: string; createdAt: string }

const LIMIT = 10

type OrdersState = {
  orders: RememberedOrder[]
  remember: (order: RememberedOrder) => void
}

export const useMyOrders = create<OrdersState>()(
  persist(
    (set) => ({
      orders: [],
      remember: (order) =>
        set((s) => {
          const known = s.orders.find((o) => o.reference === order.reference)
          if (known && known.token === order.token && known.total === order.total) return s
          const others = s.orders.filter((o) => o.reference !== order.reference)
          return { orders: [order, ...others].slice(0, LIMIT) }
        }),
    }),
    { name: 'kent-my-orders', storage: createJSONStorage(() => localStorage) },
  ),
)
