import { useMemo, useState } from 'react'
import { Helmet } from 'react-helmet-async'
import { useTranslation } from 'react-i18next'
import { useParams } from 'react-router-dom'
import { ProductGrid } from '@/components/product/ProductGrid'
import { TileImage } from '@/components/product/TileImage'
import { CollectionCard } from '@/components/sections/CollectionCard'
import { Button, ButtonLink } from '@/components/ui/Button'
import { Reveal } from '@/components/ui/Reveal'
import { ErrorState } from '@/components/ui/States'
import { SwatchButton } from '@/components/ui/Swatch'
import { Tabs } from '@/components/ui/Tabs'
import { ApiError } from '@/lib/api'
import { pageTitle } from '@/lib/format'
import { useCollection, useCollections } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'
import NotFoundPage from './NotFoundPage'

/** Collection detail (spec §9.3). */
export default function CollectionDetailPage() {
  const { slug } = useParams()
  const { t } = useTranslation()
  const lang = useLang()
  const openQuote = useQuote((s) => s.openQuote)
  const { data, isError, error, refetch } = useCollection(slug)
  const { data: all } = useCollections()
  const [type, setType] = useState('all')
  const [finish, setFinish] = useState<string | null>(null)

  const products = useMemo(
    () =>
      data?.products.filter(
        (p) =>
          (type === 'all' || p.product_type === type) &&
          (!finish || p.finishes.some((f) => f.slug === finish)),
      ),
    [data, type, finish],
  )

  if (isError && error instanceof ApiError && error.status === 404) return <NotFoundPage />
  if (isError)
    return (
      <div className="container-k section pt-40">
        <ErrorState onRetry={() => refetch()} />
      </div>
    )
  if (!data) return <div className="min-h-screen" aria-busy="true" />

  const others = all?.filter((c) => c.slug !== data.slug).slice(0, 3) ?? []
  const collectionRef = { slug: data.slug, name: data.name }

  return (
    <>
      <Helmet>
        <title>{pageTitle(data.seo.title)}</title>
        <meta name="description" content={data.seo.description} />
      </Helmet>

      <section className="border-b border-line pt-28 lg:pt-32">
        <div className="container-k grid items-center gap-10 pb-16 lg:grid-cols-12 lg:gap-16 lg:pb-24">
          <div className="lg:order-2 lg:col-span-7">
            <TileImage
              image={data.hero_image ?? data.cover_image}
              sizes="(min-width: 1024px) 56vw, 100vw"
              alt={data.name}
              priority
              className="aspect-[4/3]"
            />
          </div>
          <div className="lg:col-span-5">
            {data.piece_count ? (
              <p className="t-eyebrow num text-gold-text">
                {t('collections.pieces', { count: data.piece_count })}
              </p>
            ) : null}
            <h1 className="t-display mt-3">{data.name}</h1>
            {data.descriptor && <p className="t-h3 mt-4 text-fg-muted">{data.descriptor}</p>}
            {data.story && <p className="mt-6 max-w-[52ch] text-fg-muted">{data.story}</p>}
            <Button
              className="mt-10"
              onClick={() => openQuote({ collection: collectionRef, source: 'collection' })}
            >
              {t('cta.requestQuote')}
            </Button>
          </div>
        </div>
      </section>

      {/* Sticky sub-bar: type tabs + finish filter */}
      <div className="bg-bg/95 sticky top-[76px] z-20 border-b border-line backdrop-blur">
        <div className="container-k flex flex-wrap items-center justify-between gap-x-8 gap-y-2 py-3">
          {data.product_types.length > 1 && (
            <Tabs
              label={t('collections.filterType')}
              value={type}
              onChange={setType}
              items={[
                { value: 'all', label: t('tabs.all') },
                ...data.product_types.map((pt) => ({ value: pt.slug, label: pt.name })),
              ]}
            />
          )}
          {data.finishes.length > 1 && (
            <div
              className="flex items-center gap-1"
              role="group"
              aria-label={t('collections.filterFinish')}
            >
              <button
                type="button"
                onClick={() => setFinish(null)}
                aria-pressed={finish === null}
                className="min-h-11 px-3 text-sm text-fg-muted aria-pressed:text-fg"
              >
                {t('collections.allFinishes')}
              </button>
              {data.finishes.map((f) => (
                <SwatchButton
                  key={f.slug}
                  finish={f}
                  selected={finish === f.slug}
                  onSelect={() => setFinish(finish === f.slug ? null : f.slug)}
                />
              ))}
            </div>
          )}
        </div>
      </div>

      <section className="section container-k" aria-label={data.name}>
        <ProductGrid products={products} emptyText={t('collections.empty')} />
      </section>

      {data.full_set && (
        <section className="border-t border-line bg-surface">
          <Reveal className="container-k section grid items-center gap-10 lg:grid-cols-12 lg:gap-16">
            <div className="lg:col-span-7">
              <TileImage
                image={data.full_set.image}
                sizes="(min-width: 1024px) 56vw, 100vw"
                alt={data.full_set.name}
                className="aspect-[4/3]"
              />
            </div>
            <div className="lg:col-span-5">
              <p className="t-eyebrow text-gold-text">{t('collections.completeSet')}</p>
              <h2 className="t-h1 mt-3">{data.full_set.name}</h2>
              <p className="mt-5 text-fg-muted">{t('collections.completeSetBody')}</p>
              <div className="mt-10 flex flex-wrap gap-3">
                <Button
                  onClick={() =>
                    openQuote({
                      product: { slug: data.full_set!.slug, name: data.full_set!.name },
                      collection: collectionRef,
                      source: 'collection-full-set',
                    })
                  }
                >
                  {t('cta.requestQuoteFullSet')}
                </Button>
                <ButtonLink variant="secondary" to={lp(lang, `/products/${data.full_set.slug}`)}>
                  {t('cta.view')}
                </ButtonLink>
              </div>
            </div>
          </Reveal>
        </section>
      )}

      <section className="container-k section border-t border-line">
        <Reveal className="flex flex-col items-start justify-between gap-8 lg:flex-row lg:items-end">
          <div className="max-w-xl">
            <h2 className="t-h2">{t('collections.personalizeTitle')}</h2>
            <p className="mt-4 text-fg-muted">{t('collections.personalizeBody')}</p>
          </div>
          <ButtonLink
            variant="secondary"
            to={`${lp(lang, '/personalization')}?collection=${data.slug}`}
          >
            {t('cta.personalizeCollection')}
          </ButtonLink>
        </Reveal>
      </section>

      {others.length > 0 && (
        <section
          className="container-k section border-t border-line"
          aria-labelledby="others-title"
        >
          <h2 id="others-title" className="t-h2">
            {t('collections.others')}
          </h2>
          <ul className="mt-12 grid gap-x-6 gap-y-12 sm:grid-cols-3">
            {others.map((c) => (
              <li key={c.slug}>
                <CollectionCard collection={c} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  )
}
