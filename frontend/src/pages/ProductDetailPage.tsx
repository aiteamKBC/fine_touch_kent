import { BackButton } from '@/components/layout/BackButton'
import { Box, Gift, Lock, ShieldCheck, ShoppingBag, Trash2 } from 'lucide-react'
import { useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { Availability } from '@/components/home/ShopBits'
import { cartLineFor } from '@/lib/shop'
import { useCartToggle } from '@/lib/useCartToggle'
import { FinishPicker } from '@/components/product/FinishPicker'
import { ProductGallery } from '@/components/product/ProductGallery'
import { ProductMedia, type MediaView } from '@/components/product/ProductMedia'
import { TryOnDeskButton } from '@/components/product/TryOnDesk'
import { ProductGrid } from '@/components/product/ProductGrid'
import { SetDetail } from '@/components/product/SetDetail'
import { AccordionItem } from '@/components/ui/Accordion'
import { Button, ButtonAnchor } from '@/components/ui/Button'
import { WhatsappIcon } from '@/components/ui/Icons'
import { ErrorState } from '@/components/ui/States'
import { ApiError } from '@/lib/api'
import { useProduct, useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { whatsappLink } from '@/lib/whatsapp'
import { QtyStepper } from '@/components/ui/QtyStepper'
import { useCart } from '@/stores/cart'
import { useQuote } from '@/stores/quote'
import NotFoundPage from './NotFoundPage'

/** Product detail (spec §9.4). */
export default function ProductDetailPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const { slug } = useParams()
  const { t } = useTranslation()
  const lang = useLang()
  const openQuote = useQuote((s) => s.openQuote)
  const { data: product, isError, error, refetch } = useProduct(slug)
  const { data: settings } = useSettings()
  const [picked, setPicked] = useState<string | null>(null)
  const [qty, setQty] = useState(1)
  const addToCart = useCart((s) => s.add)
  // "View in 3D" in the side panel switches the media to the 3D viewer and brings it into view.
  const [mediaView, setMediaView] = useState<MediaView>('3d')
  const mediaRef = useRef<HTMLDivElement>(null)
  const show3d = () => {
    setMediaView('3d')
    const el = mediaRef.current
    if (!el) return
    const header = document.querySelector('header')?.getBoundingClientRect().bottom ?? 0
    const top = el.getBoundingClientRect().top - Math.max(header, 0) - 16
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    window.scrollTo({ top: window.scrollY + top, behavior: reduce ? 'auto' : 'smooth' })
  }

  // The visitor's pick if this product offers it, else the product's default finish.
  const finish =
    picked && product?.finishes.some((f) => f.slug === picked)
      ? picked
      : product?.finishes.some((f) => f.slug === searchParams.get('finish'))
        ? searchParams.get('finish')
        : (product?.default_finish ?? product?.finishes[0]?.slug ?? null)

  const images = useMemo(() => {
    if (!product) return []
    const byFinish = finish ? product.images_by_finish[finish] : undefined
    return byFinish?.length ? byFinish : product.images
  }, [product, finish])

  // The line “add to cart” puts in the cart; once it is there the button removes it.
  const selected = product?.finishes.find((f) => f.slug === finish)
  const cart = useCartToggle(
    product && product.price !== null
      ? {
          slug: product.slug,
          name: product.name,
          collection: product.collection.name,
          finish: selected
            ? { slug: selected.slug, name: selected.name, hex: selected.swatch_hex }
            : null,
          image: images[0]?.renditions.thumb ?? images[0]?.src ?? null,
          unitPrice: product.price,
        }
      : null,
  )

  if (isError && error instanceof ApiError && error.status === 404) return <NotFoundPage />
  if (isError)
    return (
      <div className="container-k section pt-40">
        <BackButton />
        <ErrorState onRetry={() => refetch()} />
      </div>
    )
  if (!product) return <div className="min-h-screen" aria-busy="true" />

  const selectedFinish = product.finishes.find((f) => f.slug === finish)
  const whatsapp = whatsappLink(
    settings?.site.whatsapp,
    `${t('product.whatsappText', { name: product.name })}${selectedFinish ? ` (${selectedFinish.name})` : ''}\n${window.location.href}`,
  )
  const quoteContext = {
    product: { slug: product.slug, name: product.name },
    collection: product.collection,
    finish: selectedFinish ? { slug: selectedFinish.slug, name: selectedFinish.name } : undefined,
    source: 'product',
  }

  // Complete desk sets have their own layout (design 22): the set, then its pieces.
  if (product.is_full_set)
    return (
      <>
        <SetDetail key={product.slug} product={product} />
      </>
    )

  return (
    <>
      <div className="product-editorial container-k pt-28 lg:pt-32">
        <BackButton />
        <nav aria-label={t('product.breadcrumb')} className="text-sm text-fg-muted">
          <ol className="flex flex-wrap items-center gap-2">
            <li>
              <Link to={lp(lang)} className="hover:text-fg">
                {t('nav.home')}
              </Link>
            </li>
            <li aria-hidden="true">/</li>
            <li>
              <Link
                to={lp(lang, `/collections/${product.collection.slug}`)}
                className="hover:text-fg"
              >
                {product.collection.name}
              </Link>
            </li>
            <li aria-hidden="true">/</li>
            <li aria-current="page" className="text-fg">
              {product.name}
            </li>
          </ol>
        </nav>

        <div className="mt-8 grid gap-12 pb-20 lg:grid-cols-12 lg:gap-16 lg:pb-28">
          <div className="lg:col-span-7" ref={mediaRef}>
            <ProductMedia
              key={product.slug}
              product={product}
              finish={selectedFinish ?? null}
              images={images}
              view={mediaView}
              onViewChange={setMediaView}
              gallery={
                <ProductGallery
                  key={`${product.slug}:${finish ?? 'all'}`}
                  images={images}
                  name={product.name}
                />
              }
            />
          </div>

          <div className="lg:col-span-5">
            <div className="lg:sticky lg:top-28">
              <Link
                to={lp(lang, `/collections/${product.collection.slug}`)}
                className="t-eyebrow text-gold-text hover:text-gold-soft"
              >
                {product.collection.name}
              </Link>
              <h1 className="t-h1 mt-3">{product.name}</h1>
              {product.short_description && (
                <p className="mt-5 text-fg-muted">{product.short_description}</p>
              )}

              <div className="mt-8">
                <Availability inStock={product.in_stock !== false} stockLeft={product.stock_left} />
                <FinishPicker finishes={product.finishes} value={finish} onChange={setPicked} />
              </div>

              <div className="mt-8 border-y border-line">
                <AccordionItem title={lang === 'ar' ? 'إضافة تخصيص' : 'Make it personal'}>
                  <p className="mb-4 text-sm text-fg-muted">
                    {lang === 'ar'
                      ? 'تفاصيل تحمل اسمكم. اختاروا النقش والخامة وعاينوا لوحة الاسم قبل إرسال الطلب.'
                      : 'An unmistakably personal detail. Choose a finish and preview your engraved nameplate.'}
                  </p>
                  <Link
                    className="link-quiet"
                    to={lp(lang, `/personalization?product=${product.slug}`)}
                  >
                    {t('cta.designNameplate')}
                  </Link>
                </AccordionItem>
              </div>

              {product.in_stock !== false && product.is_purchasable && product.price !== null && (
                <div className="mt-8 flex flex-wrap items-center gap-3">
                  <QtyStepper value={qty} onChange={setQty} max={product.stock_left ?? 20} />
                  <Button
                    onClick={() => {
                      const line = cartLineFor(product, finish)
                      if (!line) return
                      if (!cart.inCart)
                        addToCart(line, Math.min(qty, product.stock_left ?? 20), { silent: true })
                      useCart.getState().closeDrawer()
                      navigate(lp(lang, '/checkout'))
                    }}
                  >
                    {lang === 'ar' ? 'اشترِ الآن' : 'Buy now'}
                  </Button>
                  <Button
                    variant="secondary"
                    className="flex-1"
                    onClick={() => cart.toggle(Math.min(qty, product.stock_left ?? 20))}
                  >
                    {cart.inCart ? (
                      <Trash2 size={18} strokeWidth={1.4} aria-hidden="true" />
                    ) : (
                      <ShoppingBag size={18} strokeWidth={1.4} aria-hidden="true" />
                    )}
                    {cart.inCart
                      ? lang === 'ar'
                        ? 'إزالة من السلة'
                        : 'Remove from cart'
                      : t('cta.addToCart')}
                  </Button>
                </div>
              )}

              <div className="mt-10 flex flex-col gap-3 sm:flex-row lg:flex-col xl:flex-row">
                <Button className="flex-1" onClick={() => openQuote(quoteContext)}>
                  {t('cta.requestQuote')}
                </Button>
                {whatsapp && (
                  <ButtonAnchor
                    href={whatsapp}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-1"
                  >
                    <WhatsappIcon size={18} />
                    {t('cta.whatsapp')}
                  </ButtonAnchor>
                )}
              </div>
              {product.model_3d && (
                <Button variant="secondary" className="mt-3 w-full" onClick={show3d}>
                  <Box size={18} strokeWidth={1.4} aria-hidden="true" />
                  {lang === 'ar' ? 'شاهد القطعة ثلاثية الأبعاد' : 'View the piece in 3D'}
                </Button>
              )}
              <TryOnDeskButton
                product={product}
                finish={selectedFinish ?? null}
                className="btn btn-secondary mt-3 w-full"
              />

              {product.description && <p className="mt-10 text-fg-muted">{product.description}</p>}

              <div className="mt-8 border-t border-line">
                {product.materials && (
                  <AccordionItem title={t('product.materials')}>{product.materials}</AccordionItem>
                )}
                {product.dimensions && (
                  <AccordionItem title={t('product.dimensions')}>
                    <span className="num whitespace-pre-line">{product.dimensions}</span>
                  </AccordionItem>
                )}
                {product.care && (
                  <AccordionItem title={t('product.care')}>{product.care}</AccordionItem>
                )}
                <AccordionItem title={t('product.shipping')}>
                  {t('product.shippingBody')}
                </AccordionItem>
              </div>

              <ul className="mt-10 grid grid-cols-3 gap-4 text-center text-xs text-fg-muted">
                {[
                  { Icon: ShieldCheck, label: t('reassure.quality') },
                  { Icon: Gift, label: t('reassure.packaging') },
                  { Icon: Lock, label: t('reassure.discretion') },
                ].map(({ Icon, label }) => (
                  <li key={label} className="flex flex-col items-center gap-3">
                    <Icon size={22} strokeWidth={1.25} className="text-gold" aria-hidden="true" />
                    {label}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>

      {product.related.length > 0 && (
        <section
          className="section container-k border-t border-line"
          aria-labelledby="related-title"
        >
          <h2 id="related-title" className="t-h2 mb-12">
            {t('product.related')}
          </h2>
          <ProductGrid products={product.related.slice(0, 3)} />
        </section>
      )}
    </>
  )
}
