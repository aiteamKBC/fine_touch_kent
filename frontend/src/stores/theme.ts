import { create } from 'zustand'

export type Theme = 'dark' | 'light'
const KEY = 'kent-theme' // read by the inline script in index.html before first paint

const initial = (): Theme => (document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light')

type ThemeState = { theme: Theme; toggle: () => void }

export const useTheme = create<ThemeState>((set, get) => ({
  theme: initial(),
  toggle: () => {
    const theme: Theme = get().theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = theme
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute('content', theme === 'dark' ? '#1C1916' : '#F7F3EC')
    try {
      localStorage.setItem(KEY, theme)
    } catch {
      // storage unavailable: the choice lasts for this page view only
    }
    set({ theme })
  },
}))
