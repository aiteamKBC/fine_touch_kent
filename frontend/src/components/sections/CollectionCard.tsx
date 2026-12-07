import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { TileImage } from '@/components/product/TileImage'
import { cx } from '@/lib/format'
import type { CollectionSummary } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'

export function CollectionCard({
  collection,
  lead = false,
  className,
}: {
  collection: CollectionSummary
  lead?: boolean
  className?: string
}) {
  const { t } = useTranslation()
  const lang = useLang()
  return (
    <Link
      to={lp(lang, `/collections/${collection.slug}`)}
      className={cx('group flex flex-col', className)}
    >
      <TileImage
        image={collection.cover_image}
        sizes={lead ? '(min-width: 1024px) 48vw, 100vw' : '(min-width: 1024px) 24vw, 50vw'}
        alt=""
        className={cx(
          'flex-1',
          lead ? 'aspect-[4/5] lg:aspect-auto lg:min-h-[560px]' : 'aspect-square',
        )}
        imgClassName="transition-transform duration-900 ease-lux group-hover:scale-[1.03] motion-reduce:transition-none"
      />
      <div className="mt-5 flex items-baseline justify-between gap-4">
        <h3 className={lead ? 't-h2' : 't-h3'}>{collection.name}</h3>
        {collection.piece_count ? (
          <span className="t-small num shrink-0 text-gold-text">
            {t('collections.pieces', { count: collection.piece_count })}
          </span>
        ) : null}
      </div>
      {collection.descriptor && (
        <p className="mt-1 text-sm text-fg-muted">{collection.descriptor}</p>
      )}
    </Link>
  )
}
