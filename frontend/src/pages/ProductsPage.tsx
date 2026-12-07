import { Select } from '@/components/ui/Select'
import { Helmet } from 'react-helmet-async'
import { useTranslation } from 'react-i18next'
import { useSearchParams } from 'react-router-dom'
import { ProductGrid } from '@/components/product/ProductGrid'
import { PageHero } from '@/components/sections/PageHero'
import { ErrorState } from '@/components/ui/States'
import { Tabs } from '@/components/ui/Tabs'
import { cx, formatNumber, pageTitle } from '@/lib/format'
import { useCollections, useProducts, useProductTypes } from '@/lib/queries'
import { useLang } from '@/lib/useLang'

const PAGE_SIZE = 12

/** All products, filterable by ?type=&collection= and paginated (spec §8, §11). */
export default function ProductsPage() {
  const { t } = useTranslation()
  const lang = useLang()
  const [params, setParams] = useSearchParams()
  const type = params.get('type') ?? ''
  const collection = params.get('collection') ?? ''
  const page = Math.max(1, Number(params.get('page')) || 1)
  const { data: types } = useProductTypes()
  const { data: collections } = useCollections()
  const products = useProducts({
    type: type || undefined,
    collection: collection || undefined,
    page,
  })
  const total = Math.max(1, Math.ceil((products.data?.count ?? 0) / PAGE_SIZE))

  const update = (key: string, value: string) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next)
    if (key === 'page') window.scrollTo({ top: 0 })
  }

  return (
    <>
      <Helmet>
        <title>{pageTitle(t('products.title'))}</title>
        <meta name="description" content={t('products.intro')} />
      </Helmet>
      <PageHero title={t('products.title')} body={t('products.intro')} />
      <section className="section container-k pt-10 lg:pt-14">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <Tabs
            label={t('essential.tabsLabel')}
            value={type || 'all'}
            onChange={(v) => update('type', v === 'all' ? '' : v)}
            items={[
              { value: 'all', label: t('tabs.all') },
              ...(types ?? []).map((pt) => ({ value: pt.slug, label: pt.name })),
            ]}
          />
          <label className="flex items-center gap-3 text-sm text-fg-muted">
            {t('products.collection')}
            <Select
              className="field min-h-[40px] w-auto py-2"
              value={collection}
              onChange={(e) => update('collection', e.target.value)}
            >
              <option value="">{t('products.allCollections')}</option>
              {collections?.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name}
                </option>
              ))}
            </Select>
          </label>
        </div>
        <div className="mt-12" aria-live="polite">
          {products.isError ? (
            <ErrorState onRetry={() => products.refetch()} />
          ) : (
            <div className={cx(products.isPlaceholderData && 'opacity-60 transition-opacity')}>
              <ProductGrid
                products={products.data?.results}
                loading={products.isPending}
                skeletonCount={PAGE_SIZE}
              />
            </div>
          )}
        </div>
        {total > 1 && (
          <nav
            aria-label={t('products.pagination')}
            className="mt-16 flex items-center justify-center gap-6 text-sm"
          >
            <button
              type="button"
              className="btn btn-secondary"
              disabled={page <= 1}
              onClick={() => update('page', String(page - 1))}
            >
              {t('products.prev')}
            </button>
            <span className="num text-fg-muted">
              {t('products.page', {
                page: formatNumber(page, lang),
                total: formatNumber(total, lang),
              })}
            </span>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={page >= total}
              onClick={() => update('page', String(page + 1))}
            >
              {t('products.next')}
            </button>
          </nav>
        )}
      </section>
    </>
  )
}
