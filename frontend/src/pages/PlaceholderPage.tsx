import { BackButton } from '@/components/layout/BackButton'
import { Helmet } from 'react-helmet-async'
import { useTranslation } from 'react-i18next'
import { PageHero } from '@/components/sections/PageHero'
import { Button, ButtonAnchor } from '@/components/ui/Button'
import { WhatsappIcon } from '@/components/ui/Icons'
import { pageTitle } from '@/lib/format'
import { useSettings } from '@/lib/queries'
import { whatsappLink } from '@/lib/whatsapp'
import { useQuote } from '@/stores/quote'

/** Stand-in for pages built in later phases, so navigation never dead-ends. */
export default function PlaceholderPage({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation()
  const openQuote = useQuote((s) => s.openQuote)
  const { data } = useSettings()
  const title = t(titleKey)
  const whatsapp = whatsappLink(data?.site.whatsapp, title)
  return (
    <>
      <Helmet>
        <title>{pageTitle(title)}</title>
        <meta name="robots" content="noindex" />
      </Helmet>
      <PageHero beforeTitle={<BackButton />} title={title} body={t('placeholder.body')}>
        <div className="mt-10 flex flex-wrap gap-3">
          <Button onClick={() => openQuote({ source: titleKey })}>{t('cta.requestQuote')}</Button>
          {whatsapp && (
            <ButtonAnchor href={whatsapp} target="_blank" rel="noopener noreferrer">
              <WhatsappIcon size={18} />
              {t('cta.whatsapp')}
            </ButtonAnchor>
          )}
        </div>
      </PageHero>
    </>
  )
}
