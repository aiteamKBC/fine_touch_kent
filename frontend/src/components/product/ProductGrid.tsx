import { useTranslation } from 'react-i18next'
import { Reveal } from '@/components/ui/Reveal'
import { TileSkeleton } from '@/components/ui/States'
import type { ProductTile as Tile } from '@/lib/types'
import { ProductTile } from './ProductTile'

/** 3 columns desktop, 2 compact columns from 375px, 1 below (spec §9.1). */
export function ProductGrid({
  products,
  loading,
  id,
  emptyText,
  skeletonCount = 6,
}: {
  products: Tile[] | undefined
  loading?: boolean
  id?: string
  emptyText?: string
  skeletonCount?: number
}) {
  const { t } = useTranslation()
  if (!loading && products && products.length === 0) {
    return (
      <p id={id} className="border-y border-line py-12 text-center text-fg-muted">
        {emptyText ?? t('products.empty')}
      </p>
    )
  }
  return (
    <ul
      id={id}
      className="grid grid-cols-1 gap-x-4 gap-y-10 xs:grid-cols-2 md:gap-x-6 lg:grid-cols-3 lg:gap-y-14"
      aria-busy={loading || undefined}
    >
      {loading && !products ? (
        <TileSkeleton count={skeletonCount} />
      ) : (
        products?.map((p, i) => (
          <Reveal as="li" key={p.slug} delay={Math.min(i, 5) * 0.08}>
            <ProductTile product={p} priority={i < 3} />
          </Reveal>
        ))
      )}
    </ul>
  )
}
