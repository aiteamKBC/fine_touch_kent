import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'

/**
 * Preview mode from the approved designs (21–23): a bar above the header says the prices and
 * figures are trial values, and “تجريبي” labels mark them on the page. On by default in
 * development; set VITE_DEMO_MODE=true or false to choose explicitly (e.g. a staging build).
 */
export const DEMO_MODE = import.meta.env.VITE_DEMO_MODE
  ? import.meta.env.VITE_DEMO_MODE === 'true'
  : import.meta.env.DEV

/** Django admin, opened by the bar's “إدارة” switch. */
export const ADMIN_URL = import.meta.env.VITE_ADMIN_URL || '/admin/'

type PreviewState = {
  /** Show the “trial price / trial order” labels on the page. */
  labels: boolean
  setLabels: (labels: boolean) => void
}

export const usePreview = create<PreviewState>()(
  persist(
    (set) => ({
      labels: true,
      setLabels: (labels) => set({ labels }),
    }),
    { name: 'kent-preview', storage: createJSONStorage(() => localStorage) },
  ),
)

/** True when the trial labels should be on the page. */
export function useDemoLabels(): boolean {
  const labels = usePreview((s) => s.labels)
  return DEMO_MODE && labels
}
