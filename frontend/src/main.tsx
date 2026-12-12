import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { domAnimation, LazyMotion, MotionConfig } from 'framer-motion'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { HelmetProvider } from 'react-helmet-async'
import { RouterProvider } from 'react-router-dom'
import { router } from '@/app/router'
import '@/i18n'
import { captureUtm } from '@/lib/utm'
import '@/styles/index.css'
import '@/styles/royal.css'
import '@/styles/reference.css'
import '@/styles/site.css'
import '@/styles/kent-v2.css'
import '@/styles/purchase-design.css'
import '@/styles/comfort.css'
import '@/styles/select.css'
import '@/styles/modal.css'
import '@/styles/typography.css'
import '@/styles/wood-texture.css'

captureUtm()

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 5 * 60 * 1000, refetchOnWindowFocus: false, retry: 1 },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <HelmetProvider>
      <QueryClientProvider client={queryClient}>
        <LazyMotion features={domAnimation} strict>
          <MotionConfig reducedMotion="always">
            <RouterProvider router={router} />
          </MotionConfig>
        </LazyMotion>
      </QueryClientProvider>
    </HelmetProvider>
  </StrictMode>,
)

// Colour transitions only after the first paint, so the initial theme never animates.
requestAnimationFrame(() => document.documentElement.classList.add('theme-ready'))
