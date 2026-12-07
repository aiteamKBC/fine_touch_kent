import { create } from 'zustand'

/** Cookie consent (spec §8, §13.2). Analytics load only after "all" — wired in Phase 7. */
export type Consent = 'all' | 'necessary' | null

const read = (): Consent => {
  const m = document.cookie.match(/(?:^|;\s*)consent=(all|necessary)(?:;|$)/)
  return (m?.[1] as Consent) ?? null
}

type ConsentState = { consent: Consent; choose: (c: Exclude<Consent, null>) => void }

export const useConsent = create<ConsentState>((set) => ({
  consent: read(),
  choose: (consent) => {
    document.cookie = `consent=${consent}; Path=/; Max-Age=${60 * 60 * 24 * 365}; SameSite=Lax`
    set({ consent })
  },
}))
