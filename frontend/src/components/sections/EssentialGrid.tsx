import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ProductGrid } from '@/components/product/ProductGrid'
import { Reveal } from '@/components/ui/Reveal'
import { ErrorState } from '@/components/ui/States'
import { Tabs } from '@/components/ui/Tabs'
import { useProducts, useProductTypes } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { Link } from 'react-router-dom'

/** "Only the Essential, Always the Exceptional" + pill tabs + 6 tiles (spec §9.1 · 2). */
export function EssentialGrid() {
  const { t } = useTranslation()
  const lang = useLang()
  const gridId = useId()
  const [type, setType] = useState('all')
  const { data: types } = useProductTypes()
  const products = useProducts(
    type === 'all' ? { featured: true, pageSize: 6 } : { type, pageSize: 6 },
  )

  const [first, ...rest] = t('essential.line1').split(' ')
  return (
    <section className="section container-k" aria-labelledby="essential-title">
      <Reveal>
        <h2 id="essential-title" className="t-h1">
          {lang === 'en' ? (
            <>
              <em className="font-medium italic">{first}</em> {rest.join(' ')}
            </>
          ) : (
            t('essential.line1')
          )}
          <br />
          {t('essential.line2')}
        </h2>
      </Reveal>
      <Tabs
        className="mt-10 lg:mt-14"
        label={t('essential.tabsLabel')}
        controls={gridId}
        value={type}
        onChange={setType}
        items={[
          { value: 'all', label: t('tabs.all') },
          ...(types ?? []).map((pt) => ({ value: pt.slug, label: pt.name })),
        ]}
      />
      <div className="mt-10 lg:mt-14" role="tabpanel">
        {products.isError ? (
          <ErrorState onRetry={() => products.refetch()} />
        ) : (
          <ProductGrid
            id={gridId}
            products={products.data?.results.slice(0, 6)}
            loading={products.isPending}
          />
        )}
      </div>
      <div className="mt-14 text-center">
        <Link
          to={lp(lang, type === 'all' ? '/products' : `/products?type=${type}`)}
          className="link-quiet text-sm"
        >
          {t('cta.viewAll')}
        </Link>
      </div>
    </section>
  )
}
