import { ArrowLeft, ArrowRight } from 'lucide-react'
import { useState } from 'react'
import { Helmet } from 'react-helmet-async'
import { Link } from 'react-router-dom'
import { SetCard } from '@/components/product/SetCard'
import { ReferenceHero } from '@/components/sections/ReferenceHero'
import { ButtonLink } from '@/components/ui/Button'
import { pageTitle } from '@/lib/format'
import { useCollections, useProducts, useSettings } from '@/lib/queries'
import { SETS_TYPE } from '@/lib/sets'
import { collectionTitle } from '@/lib/shop'
import { lp, useLang } from '@/lib/useLang'

/** Home from the approved design (20): hero, the desk sets, then personalization. */
export default function RoyalHomePage() {
  const lang = useLang()
  const tr = (a: string, e: string) => (lang === 'ar' ? a : e)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const [collection, setCollection] = useState('')
  const { data: collections } = useCollections()
  const { data: settings } = useSettings()
  const sets = useProducts({
    type: SETS_TYPE,
    collection: collection || undefined,
    sort: 'position',
    pageSize: 12,
  })
  // The first set in catalog order leads; up to six follow.
  const [lead, ...others] = sets.data?.results ?? []
  const rest = others.slice(0, 6)
  const nameplate = settings?.media_slots.PERSONALIZATION_HERO
  const allSets = lp(lang, '/sets')

  return (
    <>
      <Helmet>
        <title>{pageTitle()}</title>
        <meta
          name="description"
          content={tr(
            'أطقم مكتبية فاخرة من الخشب الطبيعي والجلد، وتفاصيل مصممة لتليق بمكانتكم.',
            'Executive desk sets in natural wood and leather, made for a distinguished presence.',
          )}
        />
      </Helmet>
      <ReferenceHero />

      <section className="home-sets container-k" aria-labelledby="home-sets-title">
        <h2 id="home-sets-title" className="home-sets-title">
          {tr('أطقم تليق بمكتبكم', 'Sets worthy of your office')}
        </h2>
        <div className="home-sets-bar">
          <div className="sets-tabs" role="group" aria-label={tr('المجموعة', 'Collection')}>
            <button type="button" aria-pressed={!collection} onClick={() => setCollection('')}>
              {tr('الكل', 'All')}
            </button>
            {collections?.map((c) => (
              <button
                key={c.slug}
                type="button"
                aria-pressed={collection === c.slug}
                onClick={() => setCollection(c.slug)}
              >
                {collectionTitle(c, lang)}
              </button>
            ))}
          </div>
          <Link to={allSets} className="home-sets-all">
            {tr('عرض جميع الأطقم', 'View all sets')}
            <Arrow size={16} strokeWidth={1.5} aria-hidden="true" />
          </Link>
        </div>

        <div aria-live="polite" aria-busy={sets.isFetching}>
          {lead ? (
            <SetCard product={lead} variant="feature" />
          ) : (
            <span className="set-card set-card-feature is-loading" aria-hidden="true" />
          )}
          {rest.length > 0 && (
            <div className="home-sets-grid">
              {rest.map((p) => (
                <SetCard key={p.slug} product={p} variant="compact" />
              ))}
            </div>
          )}
        </div>
        <div className="home-sets-more">
          <ButtonLink to={allSets}>{tr('عرض جميع الأطقم', 'View all sets')}</ButtonLink>
        </div>
      </section>

      <section className="container-k home-band-wrap" aria-labelledby="home-personal-title">
        <div className="identity-band">
          <div className="identity-band-copy">
            <h2 id="home-personal-title">
              {tr('تخصيص يعكس هويتكم', 'Personalization that reflects you')}
            </h2>
            <p>
              {tr(
                'أضف اسم مؤسستكم أو هويتكم الخاصة على أطقم كنت بتفاصيل أنيقة وجودة متقنة.',
                'Add your organization’s name or identity to a Kent set, with refined details and careful craft.',
              )}
            </p>
            <Link to={lp(lang, '/personalization')} className="link-underline">
              {tr('تخصيص الطقم', 'Personalize a set')}
              <Arrow size={15} strokeWidth={1.5} aria-hidden="true" />
            </Link>
          </div>
          <img
            className="identity-band-photo"
            src={
              nameplate?.renditions.large ?? nameplate?.src ?? '/images/ref/nameplate-banner.webp'
            }
            alt=""
            loading="lazy"
          />
        </div>
      </section>
    </>
  )
}
