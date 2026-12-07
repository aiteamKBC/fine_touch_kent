import { Helmet } from 'react-helmet-async'
import { useTranslation } from 'react-i18next'
import { CollectionsShowcase } from '@/components/sections/CollectionsShowcase'
import { EssentialGrid } from '@/components/sections/EssentialGrid'
import { Hero } from '@/components/sections/Hero'
import { TrustStats } from '@/components/sections/TrustStats'
import { pageTitle } from '@/lib/format'

/** Home — Phase 3 sections 1, 2, 3, 6 (+ footer). Sections 4, 5, 7, 8 arrive in Phase 5. */
export default function HomePage() {
  const { t } = useTranslation()
  return (
    <>
      <Helmet>
        <title>{pageTitle()}</title>
        <meta name="description" content={t('hero.subtitle')} />
      </Helmet>
      <Hero />
      <EssentialGrid />
      <CollectionsShowcase />
      <TrustStats />
    </>
  )
}
