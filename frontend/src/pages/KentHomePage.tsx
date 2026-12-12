import { HomeBlock, HomeLayout } from '@/components/home/HomeBlock'
import { useHomeContent } from '@/lib/homeContent'
import { HomeItems } from '@/components/home/HomeItems'
import {
  Armchair,
  BookOpen,
  Download,
  Layers,
  PenLine,
  ArrowLeft,
  ArrowRight,
  MessageCircle,
} from 'lucide-react'
import { useId, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Availability } from '@/components/home/ShopBits'
import { HomeSetCard } from '@/components/home/HomeSetCard'
import { HomeFaq } from '@/components/home/HomeFaq'
import { HeroSlides } from '@/components/home/HeroSlides'
import { NameplatePhoto } from '@/components/product/NameplatePhoto'
import { useProducts, useProductTypes, useSettings } from '@/lib/queries'
import { SETS_TYPE } from '@/lib/sets'
import { setImage, setTitle } from '@/lib/shop'
import { useAssistant } from '@/stores/assistant'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/home-final.css'
import '@/styles/catalogue.css'

export default function KentHomePage() {
  const { block, text: copy, url } = useHomeContent()
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const { data: settings } = useSettings()
  const { data: types } = useProductTypes()
  const newest = useProducts({ type: SETS_TYPE, sort: 'newest', pageSize: 1 })
  const sets = useProducts({ type: SETS_TYPE, sort: 'position', pageSize: 12 })
  const featured = useProducts({ featured: true, sort: 'position', pageSize: 30 })
  const catalog = useProducts({ sort: 'position', pageSize: 60 })
  const lead = block('promos')?.products[0] ?? newest.data?.results[0]
  const autoGrid = [
    ...(featured.data?.results ?? []).filter((p) => p.is_full_set),
    ...(sets.data?.results ?? []),
  ]
    .filter(
      (p, i, all) =>
        p.collection.slug !== lead?.collection.slug &&
        all.findIndex((x) => x.collection.slug === p.collection.slug) === i,
    )
    .slice(0, 3)
  const autoPieces = [...(featured.data?.results ?? []), ...(catalog.data?.results ?? [])]
    .filter(
      (p, i, all) =>
        !p.is_full_set &&
        all.findIndex((x) => !x.is_full_set && x.product_type === p.product_type) === i,
    )
    .sort((a, b) => {
      const order = [
        'desk-pads',
        'nameplates',
        'pen-holders',
        'trays-files',
        'boxes',
        'accessories',
      ]
      return order.indexOf(a.product_type) - order.indexOf(b.product_type)
    })
    .slice(0, 3)
  const grid = block('sets')?.products_selected
    ? block('sets')!.products.filter((p) => p.is_full_set)
    : autoGrid
  const pieces = block('pieces')?.products_selected
    ? block('pieces')!.products.filter((p) => !p.is_full_set)
    : autoPieces
  const categories = (types ?? []).filter((t) => t.slug !== SETS_TYPE).slice(0, 6)
  const slot = (key: string, fallback: string) =>
    settings?.media_slots[key]?.renditions.large ?? settings?.media_slots[key]?.src ?? fallback
  const corporate = settings?.home?.corporate
  const catalogue = settings?.catalogue
  const catalogueHighlights = catalogue?.highlights.length
    ? catalogue.highlights
    : [tr('الأطقم', 'Sets'), tr('التشطيبات', 'Finishes'), tr('تفاصيل القطع', 'Piece details')]
  const [name, setName] = useState('')
  const inputId = useId()
  const navigate = useNavigate()
  const materials = [
    {
      key: 'CRAFT_WOOD',
      src: 'wood',
      title: tr('خشب طبيعي', 'Natural wood'),
      copy: tr(
        'خشب طبيعي مختار بعناية يمنح دفئًا وأناقة للمكتب.',
        'Carefully selected natural wood brings warmth to your desk.',
      ),
    },
    {
      key: 'CRAFT_LEATHER',
      src: 'leather',
      title: tr('جلد', 'Leather'),
      copy: tr('ملمس ناعم وتفاصيل خياطة راقية.', 'A soft touch with refined stitching details.'),
    },
    {
      key: 'CRAFT_GOLD',
      src: 'brass',
      title: tr('تفاصيل معدنية', 'Metal details'),
      copy: tr('لمسات معدنية أنيقة تكمل التصميم.', 'Elegant metal accents complete the design.'),
    },
  ]
  const hero = block('hero')
  const heroFromAdmin = !!(
    hero?.image ||
    hero?.video ||
    hero?.items?.some((i) => i.visible && (i.image || i.video))
  )
  return (
    <HomeLayout>
      <HomeBlock blockKey="hero" className="kh-hero" aria-labelledby="kh-title">
        <HeroSlides
          items={block('hero')?.items ?? []}
          video={block('hero')?.video}
          fallback={block('hero')?.image || slot('HERO_MAIN', '/images/ref/hero-dark.webp')}
        />
        {/* The built-in looping film is the default hero. It steps aside as soon as the admin
            sets a hero photo, video or slides (Admin → Home sections → Hero). */}
        {!heroFromAdmin && (
          <video
            className="kh-hero-video"
            autoPlay
            loop
            muted
            playsInline
            preload="auto"
            aria-hidden="true"
          >
            <source src="/images/hero-kent.webm" type="video/webm" />
          </video>
        )}
        <div className="kh-wrap kh-hero-inner">
          <div className="kh-hero-copy">
            <span className="kh-rule" />
            <h1 id="kh-title">
              {copy('hero', 'title', tr('حضور يليق بمقامكم', 'A presence worthy of you'))}
            </h1>
            <p>
              {tr(
                'أطقم مكتبية تجمع الخشب والجلد والتفاصيل الراقية.',
                'Desk sets bringing together wood, leather and refined details.',
              )}
            </p>
            <div className="kh-actions">
              <a
                className="kh-button kh-champagne"
                href={url(block('hero')?.button_url, '#home-sets')}
              >
                {tr('اكتشف الأطقم', 'Discover the sets')}
              </a>
              <a
                className="kh-button kh-outline"
                href={url(block('hero')?.secondary_url, '#home-signature')}
              >
                {tr('صمم توقيعك', 'Design your signature')}
              </a>
            </div>
          </div>
        </div>
      </HomeBlock>
      <HomeBlock blockKey="services" className="kh-service-band">
        <ul className="kh-wrap kh-services">
          <HomeItems blockKey="services">
            {[
              {
                Icon: PenLine,
                text: tr('تخصيص الاسم والشعار', 'Name & logo personalization'),
                to: '/personalization',
              },
              { Icon: Layers, text: tr('طلبات بالكميات', 'Bulk orders'), to: '/corporate' },
              { Icon: Armchair, text: tr('تجهيز المكاتب', 'Office fit-out'), to: '/corporate' },
            ].map(({ Icon, text, to }) => (
              <li key={to + text}>
                <Link to={lp(lang, to)}>
                  <Icon size={30} strokeWidth={1.3} />
                  {text}
                </Link>
              </li>
            ))}
          </HomeItems>
        </ul>
      </HomeBlock>
      <HomeBlock
        blockKey="sets"
        className="kh-wrap kh-section"
        id="home-sets"
        aria-labelledby="kh-sets-title"
      >
        <div className="kh-heading kh-heading-center">
          <h2 id="kh-sets-title">
            {copy('sets', 'title', tr('أطقم تليق بمكتبكم', 'Sets worthy of your desk'))}
          </h2>
          <p>
            {tr(
              'مجموعة مختارة من أطقم كنت، تجمع بين الخشب الطبيعي والجلد والتفاصيل المتناسقة.',
              'Selected Kent sets bring natural wood, leather and harmonious details together.',
            )}
          </p>
        </div>
        <div className="kh-grid" aria-busy={sets.isFetching}>
          {grid.map((p) => (
            <HomeSetCard product={p} key={p.slug} />
          ))}
        </div>
        {sets.isError && (
          <p role="status">
            {tr('تعذر تحميل الأطقم.', 'Unable to load sets.')}{' '}
            <button onClick={() => void sets.refetch()}>{tr('إعادة المحاولة', 'Retry')}</button>
          </p>
        )}
        <div className="kh-section-cta">
          <Link className="kh-button kh-outline" to={lp(lang, '/sets')}>
            {tr('عرض جميع الأطقم', 'View all sets')} <Arrow size={17} />
          </Link>
        </div>
      </HomeBlock>
      <HomeBlock
        blockKey="promos"
        className="kh-wrap kh-promos kh-section"
        aria-label={tr('جديد كنت وحلول المؤسسات', 'New at Kent and corporate solutions')}
      >
        <HomeItems blockKey="promos">
          {lead && (
            <article className="kh-promo kh-new">
              <div>
                <span className="kh-eyebrow">{tr('جديد كنت', 'New from Kent')}</span>
                <h2 className="kh-latin">{setTitle(lead, lang)}</h2>
                <p>
                  {lead.subtitle ||
                    tr('طقم جديد، تفاصيل متكاملة.', 'A new set, considered details.')}
                </p>
                <Link className="kh-text-link" to={lp(lang, `/products/${lead.slug}`)}>
                  {tr('اكتشف الطقم', 'Discover the set')} <Arrow size={17} />
                </Link>
              </div>
              <img
                src={setImage(lead)?.renditions.card ?? setImage(lead)?.src}
                alt={lead.name}
                loading="lazy"
              />
            </article>
          )}
          {corporate?.show !== false && (
            <article className="kh-promo kh-corporate">
              <div>
                <h2>
                  {corporate?.title || tr('تجهيز يليق بجهتكم', 'Worthy of your organization')}
                </h2>
                <p>
                  {tr(
                    'حلول مكتبية متكاملة للجهات والشركات، بتصميم متناسق وتفاصيل راقية.',
                    'Complete desk solutions for organizations, with considered design and refined details.',
                  )}
                </p>
                <Link className="kh-text-link" to={lp(lang, '/corporate')}>
                  {corporate?.button || tr('طلب مؤسسي', 'Corporate request')} <Arrow size={17} />
                </Link>
              </div>
              <img
                src={corporate?.image || slot('CORPORATE_HERO', '/images/ref/corporate-hero.webp')}
                alt=""
                loading="lazy"
              />
            </article>
          )}
        </HomeItems>
      </HomeBlock>
      <HomeBlock
        blockKey="signature"
        className="kh-signature"
        id="home-signature"
        aria-labelledby="kh-signature-title"
      >
        <div className="kh-wrap kh-signature-inner">
          <form
            onSubmit={(e) => {
              e.preventDefault()
              navigate(
                lp(
                  lang,
                  `/personalization?${new URLSearchParams({ mode: 'name', name: name.trim() })}`,
                ),
              )
            }}
          >
            <span className="kh-eyebrow">{tr('توقيع كنت', 'KENT SIGNATURE')}</span>
            <h2 id="kh-signature-title">
              {copy('signature', 'title', tr('لمكتبكم، توقيعكم', 'Your desk, your signature'))}
            </h2>
            <p>{tr('أضف اسمك أو شعار جهتك.', 'Add your name or your organization’s logo.')}</p>
            <label htmlFor={inputId}>{tr('الاسم', 'Name')}</label>
            <input
              id={inputId}
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={60}
              placeholder={tr('اكتب الاسم هنا', 'Enter your name')}
            />
            <button className="kh-button kh-champagne" type="submit">
              {tr('معاينة التخصيص', 'Preview personalization')}
            </button>
            <Link className="kh-logo-link" to={lp(lang, '/personalization?mode=logo')}>
              {tr('تخصيص شعار أو توقيع', 'Personalize a logo or signature')}
            </Link>
          </form>
          <NameplatePhoto
            src={block('signature')?.image || undefined}
            name={name.trim() || tr('الاسم الكريم', 'Your Name')}
          />
        </div>
      </HomeBlock>
      <HomeBlock
        blockKey="categories"
        className="kh-wrap kh-section"
        aria-labelledby="kh-categories-title"
      >
        <div className="kh-heading kh-heading-center">
          <h2 id="kh-categories-title">
            {copy('categories', 'title', tr('اختاروا حسب القطعة', 'Shop by piece'))}
          </h2>
        </div>
        <ul className="kh-categories">
          <HomeItems blockKey="categories">
            {categories.map((t) => (
              <li key={t.slug}>
                <Link to={lp(lang, `/products?type=${t.slug}`)}>
                  {t.image && (
                    <img src={t.image.renditions.card ?? t.image.src} alt="" loading="lazy" />
                  )}
                  <span>{t.name}</span>
                </Link>
              </li>
            ))}
          </HomeItems>
        </ul>
      </HomeBlock>
      <HomeBlock blockKey="pieces" className="kh-wrap kh-section" aria-labelledby="kh-pieces-title">
        <div className="kh-heading kh-heading-center">
          <h2 id="kh-pieces-title">
            {copy('pieces', 'title', tr('قطع تكمل مكتبكم', 'Complete your desk'))}
          </h2>
          <p>
            {tr(
              'اكتشفوا مجموعة من القطع الأساسية لتنسيق مكتبكم بأسلوب متكامل.',
              'Discover individual pieces for a beautifully coordinated desk.',
            )}
          </p>
        </div>
        <div className="kh-grid">
          {pieces.map((p) => (
            <article className="kh-piece" key={p.slug}>
              <Link to={lp(lang, `/products/${p.slug}`)}>
                {setImage(p) && (
                  <span className="kh-piece-media">
                    <img
                      src={setImage(p)?.renditions.card ?? setImage(p)?.src}
                      alt={p.name}
                      loading="lazy"
                    />
                  </span>
                )}
                <h3>{p.name}</h3>
              </Link>
              <div className="kh-piece-meta">
                <Availability inStock={p.in_stock !== false} stockLeft={p.stock_left} />
              </div>
              <Link className="kh-text-link" to={lp(lang, `/products/${p.slug}`)}>
                {tr('عرض التفاصيل', 'View details')} <Arrow size={17} />
              </Link>
            </article>
          ))}
        </div>
        <div className="kh-section-cta">
          <Link className="kh-button kh-outline" to={lp(lang, '/products')}>
            {tr('عرض جميع القطع', 'View all pieces')} <Arrow size={17} />
          </Link>
        </div>
      </HomeBlock>
      {/* Kent catalogue (approved design 2026-12-07); content in Admin → Catalogue. */}
      {catalogue?.visible && (
        <HomeBlock
          blockKey="catalogue"
          className="kh-wrap kh-section kh-catalogue"
          id="home-catalogue"
          aria-labelledby="kh-catalogue-title"
        >
          <div className="kh-catalogue-copy">
            <span className="kh-eyebrow kh-catalogue-eyebrow">
              {catalogue.eyebrow || tr('كتالوج كنت', 'KENT CATALOGUE')}
            </span>
            <h2 id="kh-catalogue-title">
              {catalogue.title || tr('كتالوج أطقم كنت', 'The Kent catalogue')}
            </h2>
            <p className="kh-catalogue-tagline">
              {catalogue.tagline || tr('عالم كنت، بين يديك.', 'The world of Kent, in your hands.')}
            </p>
            <p className="kh-catalogue-text">
              {catalogue.description ||
                tr(
                  'استعرض مجموعات كنت وتشطيباتها وتفاصيل قطعها، واختر ما يناسب مكتبك أو تجهيز جهتك.',
                  'Explore Kent collections, their finishes and piece details, and choose what suits your desk or your organization.',
                )}
            </p>
            <div className="kh-catalogue-cta">
              {(catalogue.page_count > 0 || catalogue.pdf) && (
                <div className="kh-catalogue-actions">
                  <Link className="kh-button kh-champagne" to={lp(lang, '/catalogue')}>
                    <BookOpen size={22} strokeWidth={1.5} aria-hidden="true" />
                    {catalogue.browse_label || tr('تصفّح الكتالوج', 'Browse the catalogue')}
                  </Link>
                  {catalogue.pdf && (
                    <a className="kh-button kh-catalogue-download" href={catalogue.pdf} download>
                      <Download size={22} strokeWidth={1.5} aria-hidden="true" />
                      {catalogue.download_label || tr('تحميل PDF', 'Download PDF')}
                    </a>
                  )}
                </div>
              )}
              <ul className="kh-catalogue-highlights">
                {catalogueHighlights.map((h) => (
                  <li key={h}>{h}</li>
                ))}
              </ul>
            </div>
          </div>
          <div className="kh-catalogue-media">
            <img
              src={
                catalogue.showcase_image?.renditions.large ??
                catalogue.showcase_image?.src ??
                '/images/ref/catalogue-book.webp'
              }
              alt={tr('كتالوج أطقم كنت المكتبية', 'The Kent desk set catalogue')}
              width="1045"
              height="740"
              loading="lazy"
            />
          </div>
        </HomeBlock>
      )}
      <HomeBlock blockKey="story" className="kh-story kh-section" aria-labelledby="kh-story-title">
        <div className="kh-wrap kh-story-inner">
          <img
            src={block('story')?.image || slot('CRAFT_LEATHER', '/images/ref/craft-leather.webp')}
            alt={tr('تفاصيل الجلد والخياطة', 'Leather and stitching detail')}
            loading="lazy"
          />
          <div>
            <h2 id="kh-story-title">
              {tr('عن كنت، عناية بكل تفصيلة', 'Kent, care in every detail')}
            </h2>
            <p>
              {tr(
                'إكسسوارات مكتبية تنفيذية تمنح مكتبكم حضورًا راقيًا، بخامات مختارة من الخشب الطبيعي والجلد، وتفاصيل متناسقة تعكس هوية متكاملة.',
                'Executive desk accessories crafted with natural wood, leather and considered details for a distinctive, cohesive workspace.',
              )}
            </p>
            <Link className="kh-button kh-outline" to={lp(lang, '/about')}>
              {tr('اكتشف كنت', 'Discover Kent')} <Arrow size={17} />
            </Link>
          </div>
        </div>
      </HomeBlock>
      <HomeBlock blockKey="materials" className="kh-materials" aria-labelledby="kh-materials-title">
        <div className="kh-wrap">
          <h2 id="kh-materials-title">
            {tr('خامات مختارة بعناية', 'Thoughtfully chosen materials')}
          </h2>
          <p>
            {tr(
              'مزيج متوازن من المواد الطبيعية والتفاصيل الدقيقة، لمظهر متوازن يدوم.',
              'Natural materials and precise details, balanced for lasting appeal.',
            )}
          </p>
          <div className="kh-grid">
            <HomeItems blockKey="materials">
              {materials.map((m) => (
                <article key={m.key}>
                  <img src={slot(m.key, `/images/ref/craft-${m.src}.webp`)} alt="" loading="lazy" />
                  <h3>{m.title}</h3>
                  <p>{m.copy}</p>
                </article>
              ))}
            </HomeItems>
          </div>
        </div>
      </HomeBlock>
      {/* FAQ + “Ask Kent” (approved design 2026-12-06); the contact form lives on /contact. */}
      <HomeBlock blockKey="contact" className="kh-contact-band" aria-labelledby="kh-help-title">
        <div className="kh-wrap kh-help">
          <div className="kh-help-intro">
            <p className="kh-help-eyebrow">
              {copy('contact', 'eyebrow', tr('لمساعدتكم', 'Here to help'))}
            </p>
            <h2 id="kh-help-title">
              {copy('contact', 'title', tr('نساعدكم على الاختيار', 'We help you choose'))}
            </h2>
            <p className="kh-help-lead">
              {copy(
                'contact',
                'subtitle',
                tr(
                  'لطقم مكتبكم أو تجهيز جهتكم، إجابات عن أهم التفاصيل.',
                  'Answers to the key details, for your own desk set or for fitting out your organization.',
                ),
              )}
            </p>
            <p className="kh-help-ask">{tr('لديكم سؤال آخر؟', 'Have another question?')}</p>
            <button
              type="button"
              className="kh-help-button"
              onClick={() => useAssistant.getState().setOpen(true)}
            >
              {copy('contact', 'button_text', tr('اسأل كنت', 'Ask Kent'))}
              <MessageCircle size={24} strokeWidth={1.4} aria-hidden="true" />
            </button>
          </div>
          <HomeFaq tr={tr} items={block('contact')?.items} />
        </div>
      </HomeBlock>
    </HomeLayout>
  )
}
