import { Helmet } from 'react-helmet-async'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { TileImage } from '@/components/product/TileImage'
import { PageHero } from '@/components/sections/PageHero'
import { Button, ButtonLink } from '@/components/ui/Button'
import { Reveal } from '@/components/ui/Reveal'
import { ErrorState } from '@/components/ui/States'
import { cx, pageTitle } from '@/lib/format'
import { useCollections, useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'

/** All Collections: alternating rows, image side swaps each row (spec §9.2). */
export default function CollectionsPage() {
  const { t } = useTranslation()
  const lang = useLang()
  const { data, isError, refetch, isPending } = useCollections()
  const { data: settings } = useSettings()
  const openQuote = useQuote((s) => s.openQuote)

  return (
    <>
      <Helmet>
        <title>{pageTitle(t('collections.title'))}</title>
        <meta name="description" content={t('collections.heroBody')} />
      </Helmet>
      <PageHero
        title={t('collections.heroTitle')}
        body={t('collections.heroBody')}
        photo={settings?.media_slots.COLLECTIONS_HERO}
      />
      <div className="container-k">
        {isError && (
          <div className="section">
            <ErrorState onRetry={() => refetch()} />
          </div>
        )}
        {isPending && <div className="section" aria-busy="true" />}
        <ol>
          {data?.map((c, i) => (
            <li key={c.slug} className="border-b border-line py-16 last:border-b-0 lg:py-24">
              <Reveal className="grid items-center gap-10 lg:grid-cols-12 lg:gap-16">
                <Link
                  to={lp(lang, `/collections/${c.slug}`)}
                  className={cx('group block lg:col-span-7', i % 2 === 1 && 'lg:order-2')}
                  tabIndex={-1}
                  aria-hidden="true"
                >
                  <TileImage
                    image={c.cover_image}
                    sizes="(min-width: 1024px) 56vw, 100vw"
                    alt=""
                    priority={i === 0}
                    className="aspect-[4/3]"
                    imgClassName="transition-transform duration-900 ease-lux group-hover:scale-[1.03] motion-reduce:transition-none"
                  />
                </Link>
                <div className="lg:col-span-5">
                  {c.piece_count ? (
                    <p className="t-eyebrow num text-gold-text">
                      {t('collections.pieces', { count: c.piece_count })}
                    </p>
                  ) : null}
                  <h2 className="t-h1 mt-3">
                    <Link to={lp(lang, `/collections/${c.slug}`)} className="hover:text-gold-soft">
                      {c.name}
                    </Link>
                  </h2>
                  {c.descriptor && <p className="mt-4 text-fg-muted">{c.descriptor}</p>}
                  {c.preview.length > 0 && (
                    <ul className="mt-8 grid max-w-sm grid-cols-3 gap-3">
                      {c.preview.map((p) => (
                        <li key={p.slug}>
                          <Link
                            to={lp(lang, `/products/${p.slug}`)}
                            aria-label={p.name}
                            className="block"
                          >
                            <TileImage
                              image={p.image}
                              sizes="120px"
                              alt=""
                              className="aspect-square"
                            />
                          </Link>
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="mt-10 flex flex-wrap gap-3">
                    <ButtonLink to={lp(lang, `/collections/${c.slug}`)} variant="secondary">
                      {t('cta.viewCollection')}
                    </ButtonLink>
                    <Button
                      onClick={() =>
                        openQuote({
                          collection: { slug: c.slug, name: c.name },
                          source: 'collections',
                        })
                      }
                    >
                      {t('cta.requestQuote')}
                    </Button>
                  </div>
                </div>
              </Reveal>
            </li>
          ))}
        </ol>
      </div>
    </>
  )
}
