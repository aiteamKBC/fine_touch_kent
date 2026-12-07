import { create } from 'zustand'

/** What the visitor is asking about; sent as hidden context with the quote (spec §9.4). */
export type QuoteContext = {
  product?: { slug: string; name: string }
  collection?: { slug: string; name: string }
  finish?: { slug: string; name: string }
  source?: string
  requestKind?: 'personalization'
  requestDetails?: Record<string, unknown>
  files?: File[]
}

type QuoteState = {
  open: boolean
  context: QuoteContext
  openQuote: (context?: QuoteContext) => void
  closeQuote: () => void
}

export const useQuote = create<QuoteState>((set) => ({
  open: false,
  context: {},
  openQuote: (context = {}) => set({ open: true, context }),
  closeQuote: () => set({ open: false }),
}))
