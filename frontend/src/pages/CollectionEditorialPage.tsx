import { BackButton } from '@/components/layout/BackButton'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ProductGrid } from '@/components/product/ProductGrid'
import { Button, ButtonLink } from '@/components/ui/Button'
import { ErrorState } from '@/components/ui/States'
import { ApiError } from '@/lib/api'
import { useCollection, useCollections } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'
import NotFoundPage from './NotFoundPage'

export default function CollectionEditorialPage() {
  const { slug } = useParams()
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data, isError, error, refetch } = useCollection(slug)
  const { data: collections } = useCollections()
  const [selected, setSelected] = useState({ slug, type: '' })
  const type = selected.slug === slug ? selected.type : ''
  const openQuote = useQuote((state) => state.openQuote)
  if (isError && error instanceof ApiError && error.status === 404) return <NotFoundPage />
  if (isError)
    return (
      <div className="container-k pt-32">
        <BackButton />
        <ErrorState onRetry={() => refetch()} />
      </div>
    )
  if (!data) return <div className="min-h-screen" aria-busy="true" />
  const hero = data.hero_image ?? data.cover_image
  const detail =
    data.products.find((product) => product.product_type === 'desk-pads')?.image ??
    data.products[0]?.image
  return (
    <div className="collection-editorial container-k">
      <BackButton />
      <nav className="page-crumb">
        <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link> /{' '}
        <Link to={lp(lang, '/collections')}>{tr('المجموعات', 'Collections')}</Link> / {data.name}
      </nav>
      <section className="collection-detail-hero">
        <div>
          <p className="editorial-kicker">
            <span />
            {tr('مجموعة', 'COLLECTION')}
          </p>
          <h1>{data.name}</h1>
          <p>{data.descriptor}</p>
          <Button
            className="mt-7"
            onClick={() =>
              openQuote({ collection: { slug: data.slug, name: data.name }, source: 'collection' })
            }
          >
            {tr('طلب عرض سعر', 'Request a quote')}
          </Button>
        </div>
        <div className="collection-detail-photo">
          {hero && <img src={hero.renditions.large ?? hero.src} alt={data.name} />}
        </div>
      </section>
      <section className="collection-piece-section">
        <div className="collection-piece-heading">
          <h2>{tr('استعرض قطع المجموعة', 'Explore the pieces')}</h2>
          <div className="catalog-pills">
            <button aria-pressed={!type} onClick={() => setSelected({ slug, type: '' })}>
              {tr('جميع القطع', 'All pieces')}
            </button>
            {data.product_types.map((item) => (
              <button
                key={item.slug}
                aria-pressed={type === item.slug}
                onClick={() => setSelected({ slug, type: item.slug })}
              >
                {item.name}
              </button>
            ))}
          </div>
        </div>
        <ProductGrid
          products={data.products.filter((product) => !type || product.product_type === type)}
        />
      </section>
      <section className="collection-craft">
        <div>
          <h2>{tr('حرفية التفاصيل', 'The art of the detail')}</h2>
          <p>
            {data.story ||
              tr(
                'خامات متناسقة وتفاصيل مدروسة تمنح كل قطعة حضورًا متوازنًا في مكتبكم.',
                'Harmonious materials and thoughtful details bring balance to every piece.',
              )}
          </p>
        </div>
        {detail && (
          <img
            src={detail.renditions.large ?? detail.src}
            alt={tr('تفاصيل المجموعة', 'Collection details')}
            loading="lazy"
          />
        )}
      </section>
      <section className="collection-personalize">
        <h2>{tr('خصّص قطع مجموعتك', 'Make the collection yours')}</h2>
        <p>
          {tr(
            'أضف اسمك أو شعارك بتفاصيل محفورة أنيقة.',
            'Add your name or emblem with elegant engraved details.',
          )}
        </p>
        <ButtonLink variant="secondary" to={lp(lang, `/personalization?collection=${data.slug}`)}>
          {tr('معاينة التخصيص', 'Preview personalization')}
        </ButtonLink>
      </section>
      <nav className="other-collections" aria-label={tr('المجموعات الأخرى', 'Other collections')}>
        <h2>{tr('استكشف المجموعات الأخرى', 'Explore other collections')}</h2>
        {collections
          ?.filter((item) => item.slug !== slug)
          .map((item) => (
            <Link key={item.slug} to={lp(lang, `/collections/${item.slug}`)}>
              {item.name} <span aria-hidden="true">{lang === 'ar' ? '←' : '→'}</span>
            </Link>
          ))}
      </nav>
    </div>
  )
}
