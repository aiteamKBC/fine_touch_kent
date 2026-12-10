import { Box } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { FinishPicker } from '@/components/product/FinishPicker'
import { ModelViewer3D } from '@/components/product/ModelViewer3D'
import { ProductGallery } from '@/components/product/ProductGallery'
import { TileImage } from '@/components/product/TileImage'
import { Button } from '@/components/ui/Button'
import { ErrorState } from '@/components/ui/States'
import { useProduct, useProducts } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'
import '@/styles/viewer3d.css'

/**
 * 3D showroom: every published piece or set with a 3D model, one at a time in the viewer.
 * The piece in view is kept in ?piece= so a link opens the same piece.
 */
export default function ShowroomPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const openQuote = useQuote((s) => s.openQuote)
  const [params, setParams] = useSearchParams()
  const list = useProducts({ has3d: true, sort: 'position', pageSize: 48 })
  const items = list.data?.results ?? []
  const slug = items.some((p) => p.slug === params.get('piece'))
    ? params.get('piece')!
    : items[0]?.slug
  const { data: product, isError, refetch } = useProduct(slug)
  // The visitor's finish, remembered for the piece it was chosen on.
  const [choice, setChoice] = useState<{ slug: string; finish: string } | null>(null)
  const picked = choice && choice.slug === slug ? choice.finish : null
  const setPicked = (finish: string) => slug && setChoice({ slug, finish })
  const [failed, setFailed] = useState<string | null>(null)

  useEffect(() => {
    document.title = `${tr('المعرض ثلاثي الأبعاد', '3D showroom')} | Kent Fine Touch`
  })

  const finishSlug =
    picked && product?.finishes.some((f) => f.slug === picked)
      ? picked
      : (product?.default_finish ?? product?.finishes[0]?.slug ?? null)
  const finish = product?.finishes.find((f) => f.slug === finishSlug) ?? null
  const images = product
    ? (finishSlug && product.images_by_finish[finishSlug]?.length
        ? product.images_by_finish[finishSlug]
        : product.images)
    : []

  return (
    <div className="container-k pb-24 pt-28 lg:pt-32">
      <header className="max-w-2xl">
        <h1 className="t-h1">{tr('المعرض ثلاثي الأبعاد', '3D showroom')}</h1>
        <p className="mt-4 text-fg-muted">
          {tr(
            'قلّب كل قطعة من كل زاوية، وغيّر تشطيبها، واضغط على النقاط الذهبية لتفاصيلها. على الهاتف يمكنك رؤيتها في غرفتك بمقاسها الحقيقي.',
            'Turn each piece from every angle, change its finish and tap the gold points for details. On a phone you can see it in your room at true size.',
          )}
        </p>
      </header>

      {list.isError && (
        <div className="mt-10">
          <ErrorState onRetry={() => list.refetch()} />
        </div>
      )}

      {list.isSuccess && items.length === 0 && (
        <div className="mt-12 rounded border border-line p-10 text-center">
          <Box size={28} strokeWidth={1.25} className="mx-auto text-gold" aria-hidden="true" />
          <p className="mt-4">{tr('لا توجد قطع ثلاثية الأبعاد بعد.', 'No 3D pieces yet.')}</p>
          <Link className="link-quiet mt-3 inline-block" to={lp(lang, '/products')}>
            {tr('تصفّح كل القطع بالصور', 'Browse all pieces')}
          </Link>
        </div>
      )}

      {items.length > 0 && (
        <>
          <div
            className="mt-10 flex gap-3 overflow-x-auto pb-2"
            role="group"
            aria-label={tr('اختر قطعة', 'Choose a piece')}
          >
            {items.map((p) => (
              <button
                key={p.slug}
                type="button"
                aria-pressed={p.slug === slug}
                onClick={() => setParams({ piece: p.slug }, { replace: true })}
                className={`flex w-56 flex-none items-center gap-3 rounded border p-2 text-start transition-colors ${
                  p.slug === slug ? 'border-gold' : 'border-line hover:border-line-strong'
                }`}
              >
                <span className="block h-14 w-14 flex-none overflow-hidden rounded-sm">
                  {p.image ? <TileImage image={p.image} sizes="56px" className="h-14 w-14" /> : null}
                </span>
                <span className="min-w-0">
                  <span className="block truncate text-sm">{p.name}</span>
                  <span className="block truncate text-xs text-fg-muted">{p.collection.name}</span>
                </span>
              </button>
            ))}
          </div>

          <div className="mt-8 grid gap-10 lg:grid-cols-12 lg:gap-14">
            <div className="lg:col-span-7">
              {isError ? (
                <ErrorState onRetry={() => refetch()} />
              ) : !product ? (
                <div className="v3d" aria-busy="true" />
              ) : product.model_3d && failed !== product.model_3d ? (
                <ModelViewer3D
                  key={product.model_3d}
                  product={product}
                  finish={finish}
                  poster={images[0] ?? null}
                  onFail={() => setFailed(product.model_3d ?? null)}
                />
              ) : (
                <>
                  <ProductGallery key={product.slug} images={images} name={product.name} />
                  <p className="mt-3 text-sm text-fg-muted" role="status">
                    {tr(
                      'تعذّر تشغيل العرض ثلاثي الأبعاد على هذا الجهاز، فنعرض الصور.',
                      'The 3D view could not run on this device, so the photos are shown.',
                    )}
                  </p>
                </>
              )}
            </div>

            {product && (
              <div className="lg:col-span-5">
                <div className="lg:sticky lg:top-28">
                  <p className="t-eyebrow text-gold-text">{product.collection.name}</p>
                  <h2 className="t-h2 mt-3">{product.name}</h2>
                  {product.short_description && (
                    <p className="mt-4 text-fg-muted">{product.short_description}</p>
                  )}
                  {product.dimensions && (
                    <p className="num mt-6 whitespace-pre-line text-sm">{product.dimensions}</p>
                  )}
                  <div className="mt-6">
                    <FinishPicker
                      finishes={product.finishes}
                      value={finishSlug}
                      onChange={setPicked}
                    />
                  </div>
                  <div className="mt-8 flex flex-col gap-3 sm:flex-row lg:flex-col xl:flex-row">
                    <Button
                      className="flex-1"
                      onClick={() =>
                        openQuote({
                          product: { slug: product.slug, name: product.name },
                          collection: product.collection,
                          finish: finish ? { slug: finish.slug, name: finish.name } : undefined,
                          source: 'showroom',
                        })
                      }
                    >
                      {tr('اطلب عرض سعر', 'Request a quote')}
                    </Button>
                    <Link
                      className="btn btn-secondary flex-1 text-center"
                      to={lp(lang, `/products/${product.slug}${finishSlug ? `?finish=${finishSlug}` : ''}`)}
                    >
                      {tr('صفحة القطعة', 'Product page')}
                    </Link>
                  </div>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
