import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  text: string
  /** The customer attached a picture to this message. */
  image?: boolean
  /** Object URL of that picture for this page view only (never persisted). */
  imageUrl?: string
  /** A local notice (error / unavailable), never sent back to the server. */
  notice?: boolean
}

type AssistantState = {
  open: boolean
  messages: ChatMessage[]
  setOpen: (open: boolean) => void
  add: (message: Omit<ChatMessage, 'id'>) => void
}

const uid = () => Math.random().toString(36).slice(2, 10)

/**
 * “Ask Kent”: the floating chat. Any button on the site can open it with
 * `useAssistant.getState().setOpen(true)`. The conversation lasts for the browser tab
 * (sessionStorage) so it follows the customer from page to page.
 */
export const useAssistant = create<AssistantState>()(
  persist(
    (set) => ({
      open: false,
      messages: [],
      setOpen: (open) => set({ open }),
      add: (message) => set((s) => ({ messages: [...s.messages, { ...message, id: uid() }] })),
    }),
    {
      name: 'kent-assistant',
      storage: createJSONStorage(() => sessionStorage),
      partialize: (s) => ({
        messages: s.messages
          .slice(-30)
          .map(({ id, role, text, image, notice }) => ({ id, role, text, image, notice })),
      }),
    },
  ),
)
