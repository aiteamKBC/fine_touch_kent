import { ArrowUpRight } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { ButtonLink } from '@/components/ui/Button'
import { useCollections, useSettings } from '@/lib/queries'
import { highPriority } from '@/lib/priority'
import { lp, useLang } from '@/lib/useLang'

/**
 * Home hero (spec §9.1 · 1). With a HERO_MAIN photo: full-bleed image. Until then the
 * Leyenda render stands in a pool of light on the dark stage — the white render
 * multiplies into the bright core, so no white box shows.
 */
export function Hero() {
  const { t } = useTranslation()
  const lang = useLang()
  const { data: settings } = useSettings()
  const { data: collections } = useCollections()
  const photo = settings?.media_slots.HERO_MAIN
  const mobilePhoto = settings?.media_slots.HERO_MAIN_MOBILE
  const leyenda =
    collections?.find((c) => c.slug === 'leyenda') ?? collections?.find((c) => c.is_featured)
  const render = leyenda?.hero_image ?? leyenda?.cover_image
  const year = settings?.site.founded_year
  const leyendaUrl = leyenda ? lp(lang, `/collections/${leyenda.slug}`) : lp(lang, '/collections')

  return (
    <section className="hero relative isolate flex min-h-[max(640px,100svh)] flex-col overflow-hidden">
      {photo ? (
        <>
          <picture>
            {mobilePhoto && (
              <source media="(max-width: 767px)" srcSet={mobilePhoto.srcset} sizes="100vw" />
            )}
            <img
              src={photo.renditions.large ?? photo.src}
              srcSet={photo.srcset}
              sizes="100vw"
              alt={photo.alt}
              {...highPriority}
              className="absolute inset-0 -z-20 h-full w-full object-cover"
            />
          </picture>
          <div aria-hidden="true" className="hero-scrim absolute inset-0 -z-10" />
        </>
      ) : (
        <div aria-hidden="true" className="hero-stage absolute inset-0 -z-10">
          {render && (
            <img
              src={render.renditions.large ?? render.src}
              srcSet={render.srcset}
              sizes="(min-width: 1024px) 52vw, 96vw"
              alt=""
              {...highPriority}
              className="hero-render"
            />
          )}
          <span className="hero-floor" />
        </div>
      )}

      {/* The gold circle motif (spec §7.2) points at the set and links to its collection. */}
      {leyenda && (
        <Link
          to={leyendaUrl}
          className="hero-ring hover:bg-gold/10 group absolute z-10 grid place-items-center rounded-full border border-gold text-center transition-colors"
          aria-label={t('hero.featured', { name: leyenda.name })}
        >
          <span className="t-eyebrow text-gold-text">{leyenda.name}</span>
        </Link>
      )}

      <div className="container-k relative z-10 mt-auto pb-24 pt-[52vh] lg:pb-28 lg:pt-40">
        <div className="max-w-[34rem] lg:max-w-[38rem]">
          <p className="t-eyebrow text-gold-text">
            {year ? t('hero.eyebrow', { year }) : t('hero.eyebrowNoYear')}
          </p>
          <h1 className="t-display mt-5">{t('hero.title')}</h1>
          <p className="mt-6 max-w-[30rem] text-fg-muted lg:text-[1.0625rem]">
            {t('hero.subtitle')}
          </p>
          <div className="mt-10 flex flex-wrap gap-3">
            <ButtonLink to={lp(lang, '/collections')}>{t('cta.exploreCollections')}</ButtonLink>
            <ButtonLink to={lp(lang, '/corporate')} variant="secondary">
              {t('cta.corporateRequest')}
            </ButtonLink>
          </div>
        </div>
      </div>

      {leyenda && (
        <Link
          to={leyendaUrl}
          className="absolute bottom-8 end-5 z-10 hidden items-center gap-2 text-sm text-fg-muted hover:text-fg md:inline-flex lg:end-12"
        >
          {t('hero.featured', { name: leyenda.name })}
          <ArrowUpRight
            size={16}
            strokeWidth={1.25}
            className="text-gold rtl:-scale-x-100"
            aria-hidden="true"
          />
        </Link>
      )}
      <span
        aria-hidden="true"
        className="hero-cue absolute bottom-0 start-1/2 z-10 h-14 w-px overflow-hidden bg-line"
      />
    </section>
  )
}
