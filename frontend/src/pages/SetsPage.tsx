import { BackButton } from '@/components/layout/BackButton'
import { Select } from '@/components/ui/Select'
import { Building2, ChevronLeft, ChevronRight, Search } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { SetRowCard } from '@/components/product/SetRowCard'
import { ErrorState } from '@/components/ui/States'
import { useCollections, useFinishes, useProducts } from '@/lib/queries'
import { SETS_TYPE } from '@/lib/sets'
import { collectionTitle } from '@/lib/shop'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/sets-rows.css'

/** All desk sets (approved design 2026-12-07): search, finish, sort, collection tabs, row cards. */
export default function SetsPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [params, setParams] = useSearchParams()
  const { data: collections } = useCollections()
  const { data: finishes } = useFinishes()
  const collection = params.get('collection') ?? ''
  const sets = useProducts({
    type: SETS_TYPE,
    collection: collection || undefined,
    finish: params.get('finish') || undefined,
    // Default = the order the sets are dragged into in the admin.
    sort: params.get('sort') || 'position',
    q: params.get('q') || undefined,
    pageSize: 48,
  })
  const results = sets.data?.results ?? []
  const filtered = Boolean(collection || params.get('finish') || params.get('q'))

  function update(key: string, value: string) {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }

  // An odd last set spans the whole row, as in the design.
  const lastWide = results.length % 2 === 1
  const Crumb = lang === 'ar' ? ChevronLeft : ChevronRight

  return (
    <div className="sets-page kset-page container-k">
      <div className="kset-top">
        <div className="kset-nav">
          <BackButton />
          <nav className="kset-crumb" aria-label={tr('مسار التصفح', 'Breadcrumb')}>
            <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
            <Crumb size={14} strokeWidth={1.5} aria-hidden="true" />
            <span aria-current="page">{tr('جميع الأطقم المكتبية', 'All desk sets')}</span>
          </nav>
        </div>
        <div className="kset-heading">
          <h1>{tr('جميع الأطقم المكتبية', 'All desk sets')}</h1>
          <p>
            {tr(
              'اختر الطقم الذي يلبي ذوقكم واحتياجات مكتبكم.',
              'Choose the set that suits your taste and your office.',
            )}
          </p>
        </div>
      </div>

      <div className="kset-filters">
        <form
          className="kset-search"
          role="search"
          key={params.get('q') ?? ''}
          onSubmit={(event) => {
            event.preventDefault()
            update('q', String(new FormData(event.currentTarget).get('q') ?? '').trim())
          }}
        >
          <input
            name="q"
            type="search"
            aria-label={tr('ابحث باسم الطقم أو المجموعة', 'Search by set or collection')}
            placeholder={tr('ابحث باسم الطقم أو المجموعة', 'Search by set or collection')}
            defaultValue={params.get('q') ?? ''}
            maxLength={120}
          />
          <button type="submit" aria-label={tr('بحث', 'Search')}>
            <Search size={20} strokeWidth={1.5} aria-hidden="true" />
          </button>
        </form>
        <label className="kset-select">
          <span className="sr-only">{tr('التشطيب', 'Finish')}</span>
          <Select
            value={params.get('finish') ?? ''}
            onChange={(e) => update('finish', e.target.value)}
          >
            <option value="">{tr('كل التشطيبات', 'All finishes')}</option>
            {finishes?.map((f) => (
              <option key={f.slug} value={f.slug}>
                {f.name}
              </option>
            ))}
          </Select>
        </label>
        <label className="kset-select">
          <span className="sr-only">{tr('ترتيب العرض', 'Sort')}</span>
          <Select value={params.get('sort') ?? ''} onChange={(e) => update('sort', e.target.value)}>
            <option value="">{tr('الترتيب الافتراضي', 'Default order')}</option>
            <option value="name">{tr('الاسم', 'Name')}</option>
            <option value="newest">{tr('الأحدث', 'Newest')}</option>
          </Select>
        </label>
      </div>

      <div className="kset-tabs-row">
        <div className="kset-tabs" role="group" aria-label={tr('المجموعة', 'Collection')}>
          <button type="button" aria-pressed={!collection} onClick={() => update('collection', '')}>
            {tr('الكل', 'All')}
          </button>
          {collections?.map((c) => (
            <button
              key={c.slug}
              type="button"
              aria-pressed={collection === c.slug}
              onClick={() => update('collection', c.slug)}
            >
              {collectionTitle(c, lang)}
            </button>
          ))}
        </div>
      </div>

      {sets.isError ? (
        <ErrorState onRetry={() => sets.refetch()} />
      ) : (
        <div className="kset-grid" aria-live="polite" aria-busy={sets.isFetching}>
          {!sets.data &&
            [0, 1, 2, 3].map((i) => (
              <span key={i} className="kset-card is-loading" aria-hidden="true" />
            ))}
          {results.map((p, i) => (
            <SetRowCard key={p.slug} product={p} wide={lastWide && i === results.length - 1} />
          ))}
        </div>
      )}
      {sets.data && results.length === 0 && (
        <div className="sets-empty">
          <p>
            {tr('لا توجد أطقم تطابق اختياركم.', 'No sets match your choice.')}{' '}
            {filtered && (
              <button type="button" className="link-underline" onClick={() => setParams({})}>
                {tr('عرض كل الأطقم', 'Show all sets')}
              </button>
            )}
          </p>
        </div>
      )}

      <aside className="kset-corporate" aria-labelledby="sets-corporate-title">
        <Building2 size={36} strokeWidth={1.1} aria-hidden="true" />
        <h2 id="sets-corporate-title">
          {tr('تجهيز خاص لجهتكم', 'A fit-out for your organization')}
        </h2>
        <p>
          {tr(
            'نوفر ترتيبات مخصصة لكميات المكاتب، مع إمكانية تخصيص الاسم أو الشعار على مكونات الطقم.',
            'Tailored arrangements for multiple offices, with your name or logo on the set’s pieces.',
          )}
        </p>
        <Link className="kset-corporate-btn" to={lp(lang, '/corporate')}>
          {tr('طلب مؤسسي', 'Corporate request')}
        </Link>
      </aside>
    </div>
  )
}
