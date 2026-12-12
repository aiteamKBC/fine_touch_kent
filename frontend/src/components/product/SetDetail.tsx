import { BackButton } from '@/components/layout/BackButton'
import { Box, Check, HandHeart, Images, Layers, ShoppingCart, Trash2, X, ZoomIn } from 'lucide-react'
import { useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useSearchParams, useNavigate } from 'react-router-dom'
import { Availability, Price, RuleTitle } from '@/components/home/ShopBits'
import { AccordionItem } from '@/components/ui/Accordion'
import { QtyStepper } from '@/components/ui/QtyStepper'
import { SwatchDot } from '@/components/ui/Swatch'
import { cx, formatNumber } from '@/lib/format'
import { useHomeContent } from '@/lib/homeContent'
import type { Lang } from '@/lib/i18n-config'
import { cartLineFor, setTitle } from '@/lib/shop'
import { useCartToggle } from '@/lib/useCartToggle'
import type { Finish, ProductDetail, ProductImage, SetComponent } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'
import { useCart } from '@/stores/cart'
import { useQuote } from '@/stores/quote'
import { NameplatePhoto } from './NameplatePhoto'
import { ProductGallery } from './ProductGallery'
import { ProductMedia, type MediaView } from './ProductMedia'
import { TryOnDeskButton } from './TryOnDesk'
import { SetAlbum, type AlbumPhoto } from './SetAlbum'

/** Arabic counted nouns: 1 طقم, 2 طقمان, 3–10 أطقم, 11+ طقمًا. */
function counted(
  n: number,
  lang: Lang,
  ar: [string, string, string, string],
  en: [string, string],
) {
  const num = formatNumber(n, lang)
  if (lang === 'en') return `${num} ${n === 1 ? en[0] : en[1]}`
  if (n === 1) return `${num} ${ar[0]}`
  if (n === 2) return ar[1]
  return `${num} ${n <= 10 ? ar[2] : ar[3]}`
}

function FinishTile({
  finish,
  selected,
  onSelect,
}: {
  finish: Finish
  selected: boolean
  onSelect: () => void
}) {
  return (
    <li>
      <button
        type="button"
        className={cx('finish-tile', selected && 'is-selected')}
        aria-pressed={selected}
        onClick={onSelect}
      >
        <span
          className="finish-tile-swatch"
          style={{
            background: finish.swatch_image
              ? `center/cover url(${finish.swatch_image})`
              : `linear-gradient(135deg, ${finish.swatch_hex} 0 55%, color-mix(in srgb, ${finish.swatch_hex} 55%, #000) 55%)`,
          }}
        >
          {selected && (
            <i aria-hidden="true">
              <Check size={12} strokeWidth={2.4} />
            </i>
          )}
        </span>
        <span className="finish-tile-name">{finish.name}</span>
      </button>
    </li>
  )
}

/** “Add to cart”, or “remove from cart” once the item is in it, with a matching icon. */
function CartToggleButton({
  inCart,
  onClick,
  label,
  disabled = false,
}: {
  inCart: boolean
  onClick: () => void
  /** The item's name, for screen readers. */
  label: string
  disabled?: boolean
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const Icon = inCart ? Trash2 : ShoppingCart
  return (
    <button
      type="button"
      className={cx('k-btn', inCart ? 'k-btn-outline is-in-cart' : 'k-btn-primary')}
      disabled={disabled}
      aria-label={
        inCart
          ? tr(`إزالة ${label} من السلة`, `Remove ${label} from cart`)
          : tr(`أضف ${label} إلى السلة`, `Add ${label} to cart`)
      }
      onClick={onClick}
    >
      <Icon size={16} strokeWidth={1.6} aria-hidden="true" />
      {inCart ? tr('إزالة من السلة', 'Remove from cart') : tr('أضف إلى السلة', 'Add to cart')}
    </button>
  )
}

function PieceCard({
  piece,
  set,
  shown,
  onShow,
}: {
  piece: SetComponent
  set: ProductDetail
  /** True while this piece fills the set's main photo. */
  shown: boolean
  /** Put this piece's photo in the set's main photo. */
  onShow: () => void
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const to = lp(lang, `/products/${piece.slug}`)
  const image = piece.image
  const canBuy =
    piece.is_available && piece.is_purchasable && piece.price !== null && piece.in_stock
  const cart = useCartToggle(
    canBuy
      ? {
          slug: piece.slug,
          name: piece.name,
          collection: set.collection.name,
          finish: piece.finish
            ? { slug: piece.finish.slug, name: piece.finish.name, hex: piece.finish.swatch_hex }
            : null,
          image: image?.renditions.thumb ?? image?.src ?? null,
          unitPrice: piece.price!,
        }
      : null,
  )
  return (
    <article className={cx('piece-card', shown && 'is-shown')}>
      <div className="piece-card-body">
        <h3>{piece.name}</h3>
        {piece.finishes && piece.finishes.length > 0 && (
          <ul className="shop-swatches" aria-label={tr('الألوان المتاحة', 'Available finishes')}>
            {piece.finishes.map((f) => (
              <li key={f.slug}>
                <Link to={`${to}?finish=${encodeURIComponent(f.slug)}`} aria-label={f.name}>
                  <SwatchDot finish={f} size={16} />
                </Link>
              </li>
            ))}
          </ul>
        )}
        <Availability inStock={piece.in_stock} className="is-plain" />
        <dl>
          <div>
            <dt>{tr('المقاس:', 'Size:')}</dt>
            <dd className="num">{piece.dimensions || '—'}</dd>
          </div>
          <div>
            <dt>{tr('داخل الطقم:', 'In the set:')}</dt>
            <dd className="num">{formatNumber(piece.quantity, lang)}</dd>
          </div>
        </dl>
        <div className="piece-card-actions">
          <CartToggleButton
            inCart={cart.inCart}
            disabled={!canBuy}
            onClick={() => cart.toggle()}
            label={piece.name}
          />
          {piece.is_available ? (
            <Link to={to} className="k-btn k-btn-outline">
              {tr('تفاصيل القطعة', 'Piece details')}
            </Link>
          ) : null}
        </div>
      </div>
      {image ? (
        <button
          type="button"
          className="piece-card-media is-button"
          onClick={onShow}
          aria-pressed={shown}
          aria-label={tr(
            `عرض ${piece.name} في الصورة الكبيرة`,
            `Show ${piece.name} in the large photo`,
          )}
        >
          <img
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes="(min-width: 1024px) 220px, (min-width: 640px) 30vw, 40vw"
            alt=""
            loading="lazy"
          />
          <span className="piece-card-zoom" aria-hidden="true">
            <ZoomIn size={16} strokeWidth={1.6} />
          </span>
        </button>
      ) : (
        <div className="piece-card-media" />
      )}
    </article>
  )
}

/** Full-set page from the approved design (22): the set, its pieces, contents and care. */
export function SetDetail({ product }: { product: ProductDetail }) {
  const navigate = useNavigate()
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { t } = useTranslation()
  const openQuote = useQuote((s) => s.openQuote)
  const add = useCart((s) => s.add)
  const [params] = useSearchParams()
  const [picked, setPicked] = useState<string | null>(() => {
    const requested = params.get('finish')
    return product.finishes.some((f) => f.slug === requested) ? requested : null
  })
  const [qty, setQty] = useState(1)
  // A piece the visitor asked to see larger: its photo takes the set's main photo.
  const [shownPiece, setShownPiece] = useState<number | null>(null)
  // “Personalize your set”: the main photo becomes the nameplate, as on the home page.
  const [signature, setSignature] = useState(false)
  const { block } = useHomeContent()
  const galleryRef = useRef<HTMLDivElement>(null)
  const [albumOpen, setAlbumOpen] = useState(false)
  const finish =
    picked && product.finishes.some((f) => f.slug === picked)
      ? picked
      : (product.default_finish ?? product.finishes[0]?.slug ?? null)
  const title = setTitle(product, lang)
  const inStock = product.in_stock !== false
  const line = inStock ? cartLineFor(product, finish) : null
  const heroCart = useCartToggle(line)

  const images = useMemo<ProductImage[]>(() => {
    const byFinish = finish ? product.images_by_finish[finish] : undefined
    const gallery = byFinish?.length ? byFinish : product.images
    // The admin's studio photo leads, as on the set cards.
    return product.card_image && !picked
      ? [{ ...product.card_image, id: -1, finish: null, is_primary: true }, ...gallery]
      : gallery
  }, [product, finish, picked])

  const components = product.components
  const shown = shownPiece !== null ? components[shownPiece] : undefined
  const galleryImages = useMemo<ProductImage[]>(
    () =>
      shown?.image
        ? [{ ...shown.image, id: -2, alt: shown.image.alt || shown.name }, ...images]
        : images,
    [shown, images],
  )
  // The album: the set's photos (in the chosen finish), then one photo per piece.
  const album = useMemo<AlbumPhoto[]>(() => {
    const seen = new Set<string>()
    const photos: AlbumPhoto[] = []
    const push = (key: string, image: AlbumPhoto['image'] | null, caption: string) => {
      if (!image || seen.has(image.src)) return
      seen.add(image.src)
      photos.push({ key, image, caption })
    }
    images.forEach((img, i) => push(`set-${img.id}-${i}`, img, product.name))
    components.forEach((c, i) => push(`piece-${c.slug}-${i}`, c.image, c.name))
    return photos
  }, [images, components, product.name])
  const showPiece = (i: number | null) => {
    setShownPiece(i)
    setSignature(i === null)
    bringGalleryIntoView()
  }
  // "View in 3D" in the side panel: the whole set, in the 3D viewer.
  const [mediaView, setMediaView] = useState<MediaView>('3d')
  const show3d = () => {
    setShownPiece(null)
    setSignature(false)
    setMediaView('3d')
    bringGalleryIntoView()
  }
  function bringGalleryIntoView() {
    const gallery = galleryRef.current
    if (!gallery) return
    // Bring the large photo into view below the sticky header (it sits above the pieces).
    const header = document.querySelector('header')?.getBoundingClientRect().bottom ?? 0
    const top = gallery.getBoundingClientRect().top - Math.max(header, 0) - 16
    if (top < 0 || top > window.innerHeight * 0.4) {
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      window.scrollTo({ top: window.scrollY + top, behavior: reduce ? 'auto' : 'smooth' })
    }
  }
  const units = components.reduce((n, c) => n + c.quantity, 0)
  const kinds = new Set(components.map((c) => c.product_type)).size
  const unitsText = counted(units, lang, ['وحدة', 'وحدتان', 'وحدات', 'وحدة'], ['unit', 'units'])
  const kindsText = counted(kinds, lang, ['نوع', 'نوعان', 'أنواع', 'نوعًا'], ['type', 'types'])
  const careImage = product.images.find((i) => i.id !== images[0]?.id) ?? null

  return (
    <div className="set-detail container-k">
      <BackButton fallback="/sets" />
      <div className="set-detail-top">
        <nav aria-label={tr('مسار التصفح', 'Breadcrumb')} className="k-breadcrumb">
          <ol>
            <li>
              <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
            </li>
            <li>
              <Link to={lp(lang, '/sets')}>{tr('الأطقم والمجموعات', 'Sets & collections')}</Link>
            </li>
            <li aria-current="page">{title}</li>
          </ol>
        </nav>
      </div>

      <div className="set-detail-hero">
        <div className="set-detail-info">
          <h1>
            {lang === 'ar' ? (
              <>
                طقم <span>{title}</span>
              </>
            ) : (
              <>
                <span>{title}</span> set
              </>
            )}
          </h1>
          {(product.short_description || product.description) && (
            <p className="set-detail-lead">{product.short_description || product.description}</p>
          )}
          <div className="set-detail-price">
            <div>
              <span>{tr('سعر الطقم فقط', 'Set price')}</span>
              <Price value={product.price} note={false} className="is-large" />
            </div>
            <i aria-hidden="true" />
            <div>
              <Availability inStock={inStock} className="is-plain" />
              {product.stock_left != null && product.stock_left > 0 && (
                <span className="set-detail-stock">
                  {counted(
                    product.stock_left,
                    lang,
                    ['طقم', 'طقمان', 'أطقم', 'طقمًا'],
                    ['set', 'sets'],
                  )}
                </span>
              )}
            </div>
          </div>

          {product.finishes.length > 0 && (
            <div className="set-detail-field" id="finish">
              <span className="set-detail-label">{tr('التشطيب', 'Finish')}</span>
              <ul className="finish-tiles">
                {product.finishes.map((f) => (
                  <FinishTile
                    key={f.slug}
                    finish={f}
                    selected={f.slug === finish}
                    onSelect={() => {
                      setPicked(f.slug)
                      setShownPiece(null)
                      setSignature(false)
                    }}
                  />
                ))}
              </ul>
            </div>
          )}

          {line && (
            <div className="set-detail-field is-row">
              <span className="set-detail-label">{tr('الكمية', 'Quantity')}</span>
              <QtyStepper value={qty} onChange={setQty} max={product.stock_left ?? 20} />
            </div>
          )}

          <div className="set-detail-actions">
            {line && (
              <button
                type="button"
                className="k-btn k-btn-outline"
                onClick={() => {
                  if (!heroCart.inCart)
                    add(line, Math.min(qty, product.stock_left ?? 20), { silent: true })
                  useCart.getState().closeDrawer()
                  navigate(lp(lang, '/checkout'))
                }}
              >
                {tr('اشترِ الآن', 'Buy now')}
              </button>
            )}
            {line ? (
              <CartToggleButton
                inCart={heroCart.inCart}
                onClick={() => heroCart.toggle(Math.min(qty, product.stock_left ?? 20))}
                label={product.name}
              />
            ) : (
              <button
                type="button"
                className="k-btn k-btn-primary"
                onClick={() =>
                  openQuote({
                    product: { slug: product.slug, name: product.name },
                    collection: product.collection,
                    source: 'product',
                  })
                }
              >
                {tr('اطلب عرض سعر', 'Request a quote')}
              </button>
            )}
            {/* Opens the design page for this set, with the chosen finish and quantity. */}
            <Link
              className="k-btn k-btn-outline set-detail-personalize"
              to={lp(
                lang,
                `/personalization?${new URLSearchParams({
                  product: product.slug,
                  ...(finish ? { finish } : {}),
                  qty: String(qty),
                })}`,
              )}
            >
              {tr('خصص طقمك', 'Personalize your set')}
            </Link>
            {product.model_3d && (
              <button type="button" className="k-btn k-btn-outline set-detail-3d" onClick={show3d}>
                <Box size={18} strokeWidth={1.5} aria-hidden="true" />
                {tr('شاهد الطقم ثلاثي الأبعاد', 'View the set in 3D')}
              </button>
            )}
            <TryOnDeskButton
              product={product}
              finish={product.finishes.find((f) => f.slug === finish) ?? null}
              className="k-btn k-btn-outline set-detail-3d"
            />

          </div>
        </div>
        <div className="set-detail-gallery" ref={galleryRef}>
          {(album.length > 0 || shown || signature) && (
            <div className="set-detail-showing">
              {album.length > 0 ? (
                <button
                  type="button"
                  className="set-detail-album"
                  onClick={() => setAlbumOpen(true)}
                  aria-haspopup="dialog"
                >
                  <Images size={16} strokeWidth={1.5} aria-hidden="true" />
                  {tr('مجموعة الصور:', 'Photo album:')}{' '}
                  <strong className="num">
                    {counted(
                      album.length,
                      lang,
                      ['صورة', 'صورتان', 'صور', 'صورة'],
                      ['photo', 'photos'],
                    )}
                  </strong>
                </button>
              ) : (
                <span />
              )}
              {signature && (
                <span className="set-detail-shown" role="status">
                  <span className="sr-only">
                    {tr('معروض الآن: لوحة الاسم', 'Now showing: the nameplate')}
                  </span>
                  <Link
                    className="set-detail-signature-link"
                    to={lp(lang, `/personalization?product=${product.slug}`)}
                  >
                    {tr('صمّم لوحة الاسم', 'Design the nameplate')}
                  </Link>
                  <button type="button" onClick={() => setSignature(false)}>
                    <X size={15} strokeWidth={1.6} aria-hidden="true" />
                    {tr('عرض الطقم كاملاً', 'Show the full set')}
                  </button>
                </span>
              )}
              {shown && (
                <span className="set-detail-shown" role="status">
                  <span className="sr-only">
                    {tr('معروض الآن:', 'Now showing:')} {shown.name}
                  </span>
                  <button type="button" onClick={() => setShownPiece(null)}>
                    <X size={15} strokeWidth={1.6} aria-hidden="true" />
                    {tr('عرض الطقم كاملاً', 'Show the full set')}
                  </button>
                </span>
              )}
            </div>
          )}
          {signature ? (
            <NameplatePhoto
              className="set-detail-signature"
              src={block('signature')?.image || undefined}
              name={tr('الاسم الكريم', 'Your Name')}
            />
          ) : shown ? (
            <ProductGallery
              key={`${product.slug}:${finish ?? 'all'}:${shownPiece ?? 'set'}`}
              images={galleryImages}
              name={shown?.name ?? product.name}
            />
          ) : (
            // The whole set: its 3D model when it has one, else the photos.
            <ProductMedia
              key={product.slug}
              product={product}
              finish={product.finishes.find((f) => f.slug === finish) ?? null}
              images={galleryImages}
              view={mediaView}
              onViewChange={setMediaView}
              gallery={
                <ProductGallery
                  key={`${product.slug}:${finish ?? 'all'}:set`}
                  images={galleryImages}
                  name={product.name}
                />
              }
            />
          )}
        </div>
      </div>

      {components.length > 0 && (
        <>
          <section className="set-contents" aria-label={tr('محتويات الطقم', 'Set contents')}>
            <h2>{tr('محتويات الطقم', 'Set contents')}</h2>
            <i aria-hidden="true" />
            <div>
              <p className="set-contents-count">
                {lang === 'ar' ? `${unitsText} في ${kindsText}` : `${unitsText} in ${kindsText}`}
              </p>
              <p>
                {tr(
                  `طقم متكامل من ${unitsText} مختلفة بتصميم متناسق`,
                  `A complete set of ${unitsText} in one coordinated design`,
                )}
              </p>
            </div>
          </section>

          <section className="set-detail-section" aria-labelledby="set-pieces-title">
            <RuleTitle
              id="set-pieces-title"
              sub={tr(
                `تعرفوا على وحدات طقم ${title} ومقاساتها وتفاصيلها`,
                `Meet the pieces of the ${title} set, their sizes and details`,
              )}
            >
              {tr('قطع الطقم وتفاصيلها', 'The pieces and their details')}
            </RuleTitle>
            <div className="piece-grid">
              {components.map((c, i) => (
                <PieceCard
                  key={`${c.slug}-${i}`}
                  piece={c}
                  set={product}
                  shown={shownPiece === i}
                  onShow={() => showPiece(i)}
                />
              ))}
            </div>
          </section>
        </>
      )}

      <div className="set-accordions">
        <AccordionItem title={tr('الخامات والتشطيب', 'Materials & finish')}>
          <p>
            {tr(
              'يتوفر الطقم بالتشطيبات التالية، مع إمكانية تجهيز المكاتب والطلبات بالكميات للجهات والشركات:',
              'The set comes in the finishes below; office fit-out and bulk orders are available for organizations:',
            )}
          </p>
          <ul className="set-accordion-list">
            {product.finishes.map((f) => (
              <li key={f.slug}>{f.name}</li>
            ))}
          </ul>
        </AccordionItem>
        <AccordionItem title={tr('التخصيص', 'Personalization')}>
          <p>
            {tr(
              'يمكن نقش الاسم على لوحة الاسم، وإضافة الشعار أو التوقيع حسب عرض السعر.',
              'The name can be engraved on the nameplate; a logo or signature can be added on quotation.',
            )}{' '}
            <Link
              to={lp(lang, `/personalization?product=${product.slug}`)}
              className="link-underline"
            >
              {tr('صمّم لوحة الاسم', 'Design the nameplate')}
            </Link>
          </p>
        </AccordionItem>
        <AccordionItem title={tr('العناية والخامات', 'Care & materials')} defaultOpen>
          <div className="set-care">
            {careImage && (
              <img src={careImage.renditions.card ?? careImage.src} alt="" loading="lazy" />
            )}
            <div>
              <h3>{tr('الخامات والعناية', 'Materials & care')}</h3>
              <p>
                <Layers size={22} strokeWidth={1.3} aria-hidden="true" />
                <span>
                  <strong>{tr('الخامات:', 'Materials:')}</strong>{' '}
                  {product.materials ||
                    tr(
                      'خشب طبيعي بملمس دافئ، جلد طبيعي فاخر، وتفاصيل من النحاس المصقول.',
                      'Warm natural wood, fine natural leather and polished brass details.',
                    )}
                </span>
              </p>
              <p>
                <HandHeart size={22} strokeWidth={1.3} aria-hidden="true" />
                <span>
                  <strong>{tr('العناية:', 'Care:')}</strong>{' '}
                  {product.care ||
                    tr(
                      'يُنظف بقطعة قماش ناعمة وجافة. يُفضّل تجنب المواد الكيميائية القوية أو التعرض المباشر لأشعة الشمس والرطوبة.',
                      'Wipe with a soft dry cloth. Avoid harsh chemicals, direct sunlight and damp.',
                    )}
                </span>
              </p>
            </div>
          </div>
        </AccordionItem>
        <AccordionItem title={tr('الشحن والتوصيل', 'Shipping & delivery')}>
          <p>{t('product.shippingBody')}</p>
        </AccordionItem>
      </div>

      <SetAlbum open={albumOpen} onClose={() => setAlbumOpen(false)} title={title} photos={album} />
    </div>
  )
}
