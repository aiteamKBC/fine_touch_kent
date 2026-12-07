import { BackButton } from '@/components/layout/BackButton'
import { Select } from '@/components/ui/Select'
import { Search, SlidersHorizontal, RotateCcw } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { ProductGrid } from '@/components/product/ProductGrid'
import { ErrorState } from '@/components/ui/States'
import { useCollections, useFinishes, useProducts, useProductTypes } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'

export default function CatalogPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [params, setParams] = useSearchParams()
  const { data: collections } = useCollections()
  const { data: finishes } = useFinishes()
  const { data: types } = useProductTypes()
  const page = Math.max(1, Math.floor(Number(params.get('page')) || 1))
  const products = useProducts({
    q: params.get('q') || undefined,
    type: params.get('type') || undefined,
    collection: params.get('collection') || undefined,
    finish: params.get('finish') || undefined,
    personalizable: params.get('personalizable') === '1',
    sort: params.get('sort') || undefined,
    page,
    pageSize: 9,
  })
  const pages = Math.max(1, Math.ceil((products.data?.count ?? 0) / 9))
  function update(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    if (key !== 'page') next.delete('page')
    setParams(next)
  }
  function toggle(key: string, value: string) {
    const values = (params.get(key) ?? '').split(',').filter(Boolean)
    update(
      key,
      (values.includes(value) ? values.filter((item) => item !== value) : [...values, value]).join(
        ',',
      ),
    )
  }
  return (
    <div className="catalog-page container-k">
      <BackButton />
      <nav className="page-crumb">
        <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
        <span> / </span>
        {tr('قائمة المنتجات', 'Products')}
      </nav>
      <div className="catalog-heading">
        <h1>{tr('قطع تكمل أناقة مكتبكم', 'Pieces to complete your desk')}</h1>
        <p>
          {tr(
            'تشكيلة متكاملة من إكسسوارات المكتب التنفيذية، بتفاصيل تجمع جمال الخشب وأناقة الجلد.',
            'A considered collection of executive desk accessories in wood and leather.',
          )}
        </p>
      </div>
      <div className="catalog-tools">
        <form
          className="catalog-search"
          key={params.get('q') ?? ''}
          onSubmit={(event) => {
            event.preventDefault()
            update('q', String(new FormData(event.currentTarget).get('q') ?? '').trim())
          }}
        >
          <Search size={21} />
          <input
            name="q"
            aria-label={tr('ابحث عن قطعة أو مجموعة', 'Search pieces or collections')}
            placeholder={tr('ابحث عن قطعة أو مجموعة', 'Search for a piece or collection')}
            defaultValue={params.get('q') ?? ''}
            maxLength={120}
          />
          <button type="submit">{tr('بحث', 'Search')}</button>
        </form>
        <Select
          className="field"
          aria-label={tr('ترتيب حسب', 'Sort by')}
          value={params.get('sort') ?? ''}
          onChange={(event) => update('sort', event.target.value)}
        >
          <option value="">{tr('ترتيب حسب: المختارات', 'Sort: curated')}</option>
          <option value="name">{tr('الاسم', 'Name')}</option>
          <option value="newest">{tr('الأحدث', 'Newest')}</option>
        </Select>
      </div>
      <div className="catalog-pills" role="group" aria-label={tr('نوع القطعة', 'Piece type')}>
        <button aria-pressed={!params.get('type')} onClick={() => update('type', '')}>
          {tr('الكل', 'All')}
        </button>
        {types?.map((type) => (
          <button
            key={type.slug}
            aria-pressed={params.get('type') === type.slug}
            onClick={() => update('type', type.slug)}
          >
            {type.name}
          </button>
        ))}
      </div>
      <div className="catalog-layout">
        <aside className="catalog-filters">
          <h2>
            <SlidersHorizontal size={20} />
            {tr('تصفية النتائج', 'Refine results')}
          </h2>
          <details open>
            <summary>{tr('المجموعة', 'Collection')}</summary>
            {collections?.map((collection) => (
              <label key={collection.slug}>
                <input
                  type="checkbox"
                  checked={(params.get('collection') ?? '').split(',').includes(collection.slug)}
                  onChange={() => toggle('collection', collection.slug)}
                />
                {collection.name}
              </label>
            ))}
          </details>
          <details open>
            <summary>{tr('التشطيب', 'Finish')}</summary>
            {finishes?.map((finish) => (
              <label key={finish.slug}>
                <input
                  type="checkbox"
                  checked={(params.get('finish') ?? '').split(',').includes(finish.slug)}
                  onChange={() => toggle('finish', finish.slug)}
                />
                <span className="filter-swatch" style={{ background: finish.swatch_hex }} />
                {finish.name}
              </label>
            ))}
          </details>
          <details open>
            <summary>{tr('التخصيص', 'Personalization')}</summary>
            <label>
              <input
                type="checkbox"
                checked={params.get('personalizable') === '1'}
                onChange={(event) => update('personalizable', event.target.checked ? '1' : '')}
              />
              {tr('قابل للتخصيص', 'Can be personalized')}
            </label>
            <label>
              <input
                type="checkbox"
                checked={params.get('type') === 'nameplates'}
                onChange={(event) => update('type', event.target.checked ? 'nameplates' : '')}
              />
              {tr('لوحات الأسماء', 'Nameplates')}
            </label>
          </details>
          <button className="filter-reset" onClick={() => setParams({})}>
            <RotateCcw size={17} />
            {tr('إعادة تعيين التصفية', 'Reset filters')}
          </button>
        </aside>
        <div className="catalog-results" aria-live="polite" aria-busy={products.isFetching}>
          <p className="results-count">
            {products.data
              ? tr(`${products.data.count} قطعة`, `${products.data.count} pieces`)
              : tr('جارٍ التحميل…', 'Loading…')}
          </p>
          {products.isError ? (
            <ErrorState onRetry={() => products.refetch()} />
          ) : (
            <ProductGrid
              products={products.data?.results}
              loading={products.isPending}
              skeletonCount={9}
            />
          )}
          {pages > 1 && (
            <nav className="catalog-pagination" aria-label={tr('صفحات النتائج', 'Results pages')}>
              <button disabled={page <= 1} onClick={() => update('page', String(page - 1))}>
                {tr('السابق', 'Previous')}
              </button>
              {Array.from({ length: pages }, (_, index) => index + 1)
                .filter((value) => value === 1 || value === pages || Math.abs(value - page) <= 2)
                .map((value) => (
                  <button
                    key={value}
                    aria-current={value === page ? 'page' : undefined}
                    onClick={() => update('page', String(value))}
                  >
                    {value}
                  </button>
                ))}
              <button disabled={page >= pages} onClick={() => update('page', String(page + 1))}>
                {tr('التالي', 'Next')}
              </button>
            </nav>
          )}
        </div>
      </div>
    </div>
  )
}
