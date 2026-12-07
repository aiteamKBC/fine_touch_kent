import { BackButton } from '@/components/layout/BackButton'
import { Helmet } from 'react-helmet-async'
import { useTranslation } from 'react-i18next'
import { ButtonLink } from '@/components/ui/Button'
import { pageTitle } from '@/lib/format'
import { lp, useLang } from '@/lib/useLang'

export default function NotFoundPage() {
  const { t } = useTranslation()
  const lang = useLang()
  return (
    <>
      <Helmet>
        <title>{pageTitle(t('notFound.title'))}</title>
        <meta name="robots" content="noindex" />
      </Helmet>
      <section className="container-k flex min-h-[80vh] flex-col justify-center pb-20 pt-40">
        <BackButton />
        <p className="num t-display text-gold" aria-hidden="true">
          404
        </p>
        <h1 className="t-h1 mt-4">{t('notFound.title')}</h1>
        <p className="mt-5 max-w-[48ch] text-fg-muted">{t('notFound.body')}</p>
        <div className="mt-10 flex flex-wrap gap-3">
          <ButtonLink to={lp(lang, '/collections')}>{t('cta.exploreCollections')}</ButtonLink>
          <ButtonLink to={lp(lang, '/contact')} variant="secondary">
            {t('nav.contact')}
          </ButtonLink>
        </div>
      </section>
    </>
  )
}
