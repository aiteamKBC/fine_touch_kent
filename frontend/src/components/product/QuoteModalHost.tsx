import { lazy, Suspense, useState } from 'react'
import { useQuote } from '@/stores/quote'

// The form (react-hook-form + zod) loads on first use, keeping it out of the main bundle.
const QuoteModal = lazy(() => import('./QuoteModal'))

export function QuoteModalHost() {
  const open = useQuote((s) => s.open)
  const [mounted, setMounted] = useState(false)
  if (open && !mounted) setMounted(true) // stays mounted afterwards so the exit animation runs
  if (!mounted) return null
  return (
    <Suspense fallback={null}>
      <QuoteModal />
    </Suspense>
  )
}
