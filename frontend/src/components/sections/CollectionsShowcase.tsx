import { useTranslation } from 'react-i18next'
import { Reveal } from '@/components/ui/Reveal'
import { ErrorState } from '@/components/ui/States'
import { useCollections } from '@/lib/queries'
import { CollectionCard } from './CollectionCard'
import { SectionHeader } from './SectionHeader'

/** One large lead card + 2×2 (spec §9.1 · 3). */
export function CollectionsShowcase() {
  const { t } = useTranslation()
  const { data, isError, refetch } = useCollections()
  const lead = data?.find((c) => c.is_featured) ?? data?.[0]
  const others = data?.filter((c) => c !== lead).slice(0, 4) ?? []

  return (
    <section
      className="section container-k border-t border-line"
      aria-labelledby="collections-title"
    >
      <SectionHeader id="collections-title" title={t('collections.title')}>
        <p>{t('collections.intro')}</p>
      </SectionHeader>
      {isError && (
        <div className="mt-12">
          <ErrorState onRetry={() => refetch()} />
        </div>
      )}
      {lead && (
        <div className="mt-14 grid gap-x-6 gap-y-12 lg:mt-20 lg:grid-cols-2">
          <Reveal className="flex">
            <CollectionCard collection={lead} lead className="w-full" />
          </Reveal>
          <ul className="grid grid-cols-1 gap-x-6 gap-y-12 xs:grid-cols-2">
            {others.map((c, i) => (
              <Reveal as="li" key={c.slug} delay={i * 0.08}>
                <CollectionCard collection={c} />
              </Reveal>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
