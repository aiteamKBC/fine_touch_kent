import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Modal } from '@/components/ui/Modal'
import { cx, formatNumber } from '@/lib/format'
import type { ImagePayload } from '@/lib/types'
import { useLang } from '@/lib/useLang'

export type AlbumPhoto = { key: string; image: ImagePayload; caption: string }

/**
 * Full-screen album of a set: its own photos, then each piece's photo with the piece's name.
 * Arrows, the keyboard (← →) and the thumbnail strip move between photos.
 */
export function SetAlbum({
  open,
  onClose,
  title,
  photos,
}: {
  open: boolean
  onClose: () => void
  title: string
  photos: AlbumPhoto[]
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const rtl = lang === 'ar'
  const [index, setIndex] = useState(0)
  const strip = useRef<HTMLUListElement>(null)
  const count = photos.length
  const current = photos[Math.min(index, count - 1)]
  const go = (step: number) => setIndex((i) => (i + step + count) % count)

  // Each opening starts at the first photo.
  const [wasOpen, setWasOpen] = useState(open)
  if (open !== wasOpen) {
    setWasOpen(open)
    if (open) setIndex(0)
  }

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return
      e.preventDefault()
      // In Arabic the album reads right to left, so ← moves forward.
      const forward = (e.key === 'ArrowLeft') === rtl
      setIndex((i) => (i + (forward ? 1 : -1) + count) % count)
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [open, rtl, count])

  useEffect(() => {
    strip.current
      ?.querySelector<HTMLElement>('[aria-current="true"]')
      ?.scrollIntoView({ block: 'nearest', inline: 'center' })
  }, [index, open])

  if (!current) return null
  const Prev = rtl ? ChevronRight : ChevronLeft
  const Next = rtl ? ChevronLeft : ChevronRight
  return (
    <Modal
      open={open}
      onClose={onClose}
      title={`${tr('ألبوم', 'Album')} ${title}`}
      size="full"
      bare
    >
      <div className="set-album">
        <header className="set-album-head">
          <p>
            <strong>{current.caption}</strong>
            <span className="num">
              {formatNumber(index + 1, lang)} / {formatNumber(count, lang)}
            </span>
          </p>
        </header>
        <div className="set-album-stage">
          {count > 1 && (
            <button
              type="button"
              className="set-album-nav is-prev"
              onClick={() => go(-1)}
              aria-label={tr('الصورة السابقة', 'Previous photo')}
            >
              <Prev size={26} strokeWidth={1.4} />
            </button>
          )}
          <img
            key={current.key}
            src={
              current.image.renditions.zoom ?? current.image.renditions.large ?? current.image.src
            }
            alt={current.image.alt || current.caption}
          />
          {count > 1 && (
            <button
              type="button"
              className="set-album-nav is-next"
              onClick={() => go(1)}
              aria-label={tr('الصورة التالية', 'Next photo')}
            >
              <Next size={26} strokeWidth={1.4} />
            </button>
          )}
        </div>
        {count > 1 && (
          <ul
            className="set-album-strip"
            ref={strip}
            aria-label={tr('صور الألبوم', 'Album photos')}
          >
            {photos.map((photo, i) => (
              <li key={photo.key}>
                <button
                  type="button"
                  className={cx(i === index && 'is-current')}
                  aria-current={i === index || undefined}
                  aria-label={photo.caption}
                  onClick={() => setIndex(i)}
                >
                  <img
                    src={
                      photo.image.renditions.thumb ?? photo.image.renditions.card ?? photo.image.src
                    }
                    alt=""
                    loading="lazy"
                  />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Modal>
  )
}
