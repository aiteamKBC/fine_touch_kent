import type { ImagePayload } from '@/lib/types'
import { cx } from '@/lib/format'
import { highPriority } from '@/lib/priority'

/**
 * A product render on a soft tile (spec §6.5): the white background multiplies
 * into --tile, so it sits cleanly in both themes.
 */
export function TileImage({
  image,
  sizes,
  alt,
  priority = false,
  className,
  imgClassName,
}: {
  image: ImagePayload | null | undefined
  sizes: string
  alt?: string
  priority?: boolean
  className?: string
  imgClassName?: string
}) {
  return (
    <span className={cx('tile', className)}>
      {image && (
        <img
          src={image.renditions.card ?? image.src}
          srcSet={image.srcset || undefined}
          sizes={sizes}
          alt={alt ?? image.alt}
          loading={priority ? 'eager' : 'lazy'}
          {...(priority ? highPriority : {})}
          decoding="async"
          className={cx('tile-img', imgClassName)}
        />
      )}
    </span>
  )
}
