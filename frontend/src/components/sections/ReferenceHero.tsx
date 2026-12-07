import { ButtonLink } from '@/components/ui/Button'
import { highPriority } from '@/lib/priority'
import { useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useTheme } from '@/stores/theme'

/**
 * Home hero from the approved design (20): a wide office photograph with the headline on
 * the wall side. The photo is the HERO_MAIN media slot once uploaded; until then a
 * stand-in cut from the designs (scripts/crop_reference_images.py), one per theme.
 */
export function ReferenceHero() {
  const theme = useTheme((state) => state.theme)
  const lang = useLang()
  const { data: settings } = useSettings()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const slot = settings?.media_slots.HERO_MAIN
  return (
    <section className={`home-hero home-hero-${theme}`} aria-labelledby="home-hero-title">
      <div className="home-hero-stage">
        <img
          className="home-hero-photo"
          src={slot?.renditions.large ?? slot?.src ?? `/images/ref/hero-${theme}.webp`}
          srcSet={slot?.srcset || undefined}
          sizes="100vw"
          width={1536}
          height={744}
          alt={slot?.alt ?? ''}
          decoding="async"
          {...highPriority}
        />
        <div className="home-hero-copy">
          <span className="home-hero-rule" aria-hidden="true" />
          <h1 id="home-hero-title">{tr('حضور يليق بمقامكم', 'A presence worthy of you')}</h1>
          <p className="home-hero-sub">
            {tr(
              'أطقم مكتبية فاخرة متكاملة تجمع بين فخامة الخشب الطبيعي وجودة عالية في التفاصيل المعدنية والجلدية.',
              'Complete executive desk sets in natural wood, with fine metal and leather details.',
            )}
          </p>
          <div className="home-hero-actions">
            <ButtonLink to={lp(lang, '/sets')}>{tr('تسوق الأطقم', 'Shop the sets')}</ButtonLink>
            <ButtonLink variant="secondary" to={lp(lang, '/corporate')}>
              {tr('طلب مؤسسي', 'Corporate request')}
            </ButtonLink>
          </div>
        </div>
      </div>
    </section>
  )
}
