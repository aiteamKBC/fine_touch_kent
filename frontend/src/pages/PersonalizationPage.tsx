import { Select } from '@/components/ui/Select'
import { Check, CheckCheck, Package, ShoppingCart, SlidersHorizontal } from 'lucide-react'
import { useId, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { FontPicker } from '@/components/product/FontPicker'
import { NameplatePhoto } from '@/components/product/NameplatePhoto'
import { RequestFiles } from '@/components/ui/RequestFiles'
import { RuleTitle } from '@/components/home/ShopBits'
import {
  DEFAULT_ENGRAVING,
  engravingFont,
  nameplateSnapshot,
  type EngravingStyle,
} from '@/lib/nameplate'
import { formatPrice } from '@/lib/format'
import { useProduct, useProducts, useCollection, useSettings } from '@/lib/queries'
import { cartLineFor } from '@/lib/shop'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'
import { lineKey, MAX_QTY, useCart } from '@/stores/cart'

export default function PersonalizationPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [params] = useSearchParams()
  const productSlug = params.get('product') ?? undefined
  const { data: collection } = useCollection(params.get('collection') ?? undefined)
  const selected = useProduct(productSlug)
  const candidates = useProducts({
    personalizable: true,
    collection: params.get('collection') ?? undefined,
  })
  const product = productSlug
    ? selected.data
    : candidates.data?.results.find(
        (p) => !p.is_full_set && /name|لوحة/i.test(`${p.product_type} ${p.name}`),
      )
  const { data: settings } = useSettings()
  const openQuote = useQuote((s) => s.openQuote)
  const add = useCart((s) => s.add)
  const navigate = useNavigate()
  const [name, setName] = useState(() => (params.get('name') ?? '').slice(0, 60))
  const [title, setTitle] = useState('')
  const [mode, setMode] = useState(() =>
    ['logo', 'signature'].includes(params.get('mode') ?? '') ? params.get('mode')! : 'name',
  )
  const [style, setStyle] = useState<EngravingStyle>(DEFAULT_ENGRAVING)
  // From the set page: its finish and quantity come along.
  const [pickedFinish, setFinish] = useState(() => params.get('finish') ?? '')
  const [files, setFiles] = useState<File[]>([])
  const [notes, setNotes] = useState('')
  const [busy, setBusy] = useState(false)
  const fontLabel = useId()
  const finishes = product?.finishes ?? []
  const finish =
    finishes.find((f) => f.slug === pickedFinish) ??
    finishes.find((f) => f.slug === product?.default_finish) ??
    finishes[0]
  const fee = settings?.site.personalization_fee
  const line =
    product && product.in_stock !== false && product.is_personalizable
      ? cartLineFor(product, finish?.slug)
      : null
  const canBuy = mode === 'name' && line && fee != null
  const isSet = Boolean(product?.is_full_set)
  /** “Done”: the designed set goes to the cart, in place of the same set without a design,
   * and the visitor continues straight to checkout. */
  function finishDesign() {
    if (!line || fee == null) return
    const personalized = { ...line, unitPrice: line.unitPrice + fee, personalization: details }
    const key = lineKey(personalized)
    const { lines } = useCart.getState()
    const plain = lines.find(
      (l) => l.slug === line.slug && l.finish?.slug === line.finish?.slug && !l.personalization,
    )
    const requested = Number(params.get('qty'))
    const qty = Math.max(
      1,
      Math.min(product?.stock_left ?? MAX_QTY, MAX_QTY, requested || plain?.qty || 1),
    )
    useCart.setState({ lines: lines.filter((l) => l !== plain && l.key !== key) })
    add(personalized, qty, { silent: true })
    useCart.getState().closeDrawer()
    navigate(lp(lang, '/checkout'))
  }
  const details = {
    line1: name.trim(),
    line2: title.trim(),
    style,
    style_name: engravingFont(style).ar,
    base_finish: finish?.slug ?? '',
    engraving: 'gold',
  }
  async function requestDesign() {
    setBusy(true)
    try {
      const preview =
        mode === 'name' && name.trim()
          ? await nameplateSnapshot(name.trim(), title.trim(), style)
          : null
      openQuote({
        requestKind: 'personalization',
        requestDetails: { ...details, mode, notes },
        files: preview && files.length < 3 ? [...files, preview] : files,
        product: product ? { slug: product.slug, name: product.name } : undefined,
        collection:
          !product && collection ? { slug: collection.slug, name: collection.name } : undefined,
      })
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="signature-page container-k">
      <nav aria-label={tr('مسار التصفح', 'Breadcrumb')} className="k-breadcrumb signature-crumb">
        <ol>
          <li>
            <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
          </li>
          <li aria-current="page">{tr('التخصيص', 'Personalization')}</li>
        </ol>
      </nav>
      <header className="signature-heading">
        <h1>{tr('خصّص لوحتك', 'Personalize your nameplate')}</h1>
        <p>
          {tr(
            'أضف اسمك ومسمّاك واختر تفاصيل النقش لتحصل على لوحة اسم فاخرة تعكس هويتك المهنية.',
            'Add your name and title and choose the engraving details for a fine nameplate that reflects your professional identity.',
          )}
        </p>
      </header>
      <div className="signature-workspace">
        <form
          className="signature-controls"
          onSubmit={(event) => {
            event.preventDefault()
            if (canBuy) finishDesign()
            else void requestDesign()
          }}
        >
          <div
            className="signature-tabs"
            role="group"
            aria-label={tr('نوع التخصيص', 'Personalization type')}
          >
            {[
              ['name', 'الاسم', 'Name'],
              ['logo', 'الشعار', 'Logo'],
              ['signature', 'التوقيع', 'Signature'],
            ].map(([value, ar, en]) => (
              <button
                key={value}
                type="button"
                aria-pressed={mode === value}
                onClick={() => setMode(value)}
              >
                {tr(ar, en)}
              </button>
            ))}
          </div>
          {product && <small className="signature-product">{product.name}</small>}
          {mode === 'name' ? (
            <>
              <label className="signature-row">
                <span>{tr('الاسم', 'Name')}</span>
                <input
                  className="field"
                  required
                  pattern=".*\S.*"
                  maxLength={60}
                  placeholder={tr('الاسم الكريم', 'Your name')}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </label>
              <label className="signature-row">
                <span>{tr('المسمى الوظيفي', 'Job title')}</span>
                <input
                  className="field"
                  maxLength={80}
                  placeholder={tr('المدير التنفيذي', 'Executive director')}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </label>
              <div className="signature-row">
                <span id={fontLabel}>{tr('خط الكتابة', 'Lettering')}</span>
                <FontPicker
                  value={style}
                  onChange={setStyle}
                  sample={name.trim() || tr('الاسم الكريم', 'Your name')}
                  labelId={fontLabel}
                />
                <small className="signature-hint">
                  {tr('اختر الخط وشاهد المعاينة', 'Pick a lettering and see the preview')}
                </small>
              </div>
            </>
          ) : (
            <p className="signature-mode-note">
              {tr(
                'ارفعوا ملف الشعار أو التوقيع في طلب التصميم الخاص أدناه؛ نراجعه ونرسل لكم عرض السعر والبروفة قبل التنفيذ.',
                'Upload your logo or signature below. We will review it and send a quote and artwork proof before production.',
              )}
            </p>
          )}
          {finishes.length > 0 && (
            <fieldset className="signature-row">
              <legend>{tr('التشطيب', 'Finish')}</legend>
              <div className="signature-choices">
                {finishes.map((f) => (
                  <button
                    className="choice"
                    type="button"
                    key={f.slug}
                    aria-pressed={finish?.slug === f.slug}
                    onClick={() => setFinish(f.slug)}
                  >
                    <i style={{ background: f.swatch_hex }}>
                      {finish?.slug === f.slug && <Check size={16} />}
                    </i>
                    {f.name}
                  </button>
                ))}
              </div>
            </fieldset>
          )}
          <label className="signature-row">
            <span>{tr('طريقة النقش', 'Engraving')}</span>
            <Select className="field" value="gold" onChange={() => {}}>
              <option value="gold">{tr('نقش ذهبي', 'Gold engraving')}</option>
            </Select>
          </label>
          <dl className="signature-price">
            <div>
              <dt>{isSet ? tr('سعر الطقم', 'Set price') : tr('سعر القطعة', 'Piece price')}</dt>
              <dd>
                {product?.price != null
                  ? formatPrice(product.price, lang)
                  : tr('حسب القطعة المختارة', 'Based on the selected piece')}
              </dd>
            </div>
            <div>
              <dt>{tr('تخصيص الاسم', 'Name engraving')}</dt>
              <dd>
                {mode === 'name' && fee != null
                  ? formatPrice(fee, lang)
                  : tr('حسب عرض السعر', 'On quotation')}
              </dd>
            </div>
            <div>
              <dt>{tr('الإجمالي', 'Total')}</dt>
              <dd>
                {canBuy
                  ? formatPrice(line.unitPrice + fee!, lang)
                  : tr('حسب عرض السعر', 'On quotation')}
              </dd>
            </div>
          </dl>
          {selected.isError && (
            <p role="alert">
              {tr(
                'تعذر تحميل القطعة. يرجى إعادة المحاولة.',
                'Could not load the piece. Please retry.',
              )}{' '}
              <button type="button" onClick={() => void selected.refetch()}>
                {tr('إعادة المحاولة', 'Retry')}
              </button>
            </p>
          )}
          <button
            className="k-btn k-btn-primary"
            type="submit"
            disabled={busy || Boolean(productSlug && !selected.data)}
          >
            {canBuy && <ShoppingCart size={23} />}
            {canBuy
              ? tr('تم، إتمام الشراء', 'Done, continue to checkout')
              : tr('اطلب عرض سعر للتخصيص', 'Request personalization quote')}
          </button>
        </form>
        <section className="signature-preview" aria-labelledby="signature-preview-title">
          <h2 id="signature-preview-title">{tr('معاينة التخصيص', 'Personalization preview')}</h2>
          <div className="signature-preview-stage">
            <NameplatePhoto
              name={name.trim() || tr('اسمكم الكريم', 'Your name')}
              title={title.trim()}
              style={style}
            />
          </div>
          <p className="signature-preview-note">{tr('معاينة مبدئية', 'Indicative preview')}</p>
        </section>
      </div>
      <section className="signature-custom" aria-labelledby="signature-custom-title">
        <div className="signature-custom-copy">
          <h2 id="signature-custom-title">{tr('طلب تصميم خاص', 'A bespoke design')}</h2>
          <p>
            {tr(
              'ارفع ملف الشعار أو التوقيع، وأضف ملاحظاتك لمراجعة التصميم وتسعيره.',
              'Upload your logo or signature and add your notes for the design to be reviewed and priced.',
            )}
          </p>
        </div>
        <RequestFiles files={files} onChange={setFiles} />
        <div className="signature-custom-notes">
          <label htmlFor="design-notes">{tr('ملاحظات التصميم', 'Design notes')}</label>
          <textarea
            id="design-notes"
            className="field"
            rows={3}
            maxLength={1000}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={tr(
              'مثال: استخدام الشعار بخط ذهبي، أو تعديلات خاصة في الحجم والموقع.',
              'For example: a gold logo, or a particular size and position.',
            )}
          />
        </div>
        <button
          type="button"
          className="k-btn k-btn-primary signature-custom-submit"
          disabled={busy || Boolean(productSlug && !selected.data)}
          onClick={() => void requestDesign()}
        >
          {tr('طلب عرض سعر للتصميم الخاص', 'Request a quote for the bespoke design')}
        </button>
      </section>
      <section className="signature-process">
        <RuleTitle>{tr('خطوات التخصيص', 'Personalization steps')}</RuleTitle>
        <ol>
          {[
            {
              Icon: SlidersHorizontal,
              title: tr('اختيار التفاصيل', 'Choose the details'),
              body: tr(
                'حدد الاسم أو الشعار أو التوقيع، والخط والتشطيب المطلوب.',
                'Choose the name, logo or signature, lettering and finish.',
              ),
            },
            {
              Icon: CheckCheck,
              title: tr('اعتماد البروفة', 'Approve the artwork'),
              body: tr(
                'نشارككم بروفة التصميم للمراجعة والتأكيد على التفاصيل.',
                'Review the artwork proof and confirm the details.',
              ),
            },
            {
              Icon: Package,
              title: tr('التنفيذ', 'Production'),
              body: tr(
                'بعد اعتماد البروفة، يتم تنفيذ القطعة بأعلى جودة وإتقان.',
                'Your approved design is carefully crafted into your piece.',
              ),
            },
          ].map(({ Icon, title: heading, body }, i) => (
            <li key={i}>
              <Icon />
              <span className="signature-step-number">{i + 1}</span>
              <div>
                <h3>{heading}</h3>
                <p>{body}</p>
              </div>
            </li>
          ))}
        </ol>
        <p className="signature-proof">
          <CheckCheck />
          {tr('اعتماد البروفة قبل التنفيذ.', 'Artwork approval before production.')}
        </p>
      </section>
    </div>
  )
}
