import { Pause, Play } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { highPriority } from '@/lib/priority'
import type { HomeItem } from '@/lib/types'
import { useLang } from '@/lib/useLang'

const IMAGE_SECONDS = 7

const reducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * Background of the home hero. Each visible hero item with an image or a video (Admin → Home
 * sections → Hero → items) is one slide, in item order. Images stay IMAGE_SECONDS; a video plays
 * to its end (muted), then the next slide fades in. No slides → the section's own background:
 * its video (looping, `fallback` as poster) or the single fallback photo.
 */
export function HeroSlides({
  items,
  fallback,
  video,
}: {
  items: HomeItem[]
  fallback: string
  video?: string | null
}) {
  const lang = useLang()
  const listed = items.filter((i) => i.visible && (i.image || i.video))
  // The section's own video acts as one looping slide, so pause and reduced motion apply to it too.
  const slides: HomeItem[] = listed.length
    ? listed
    : video
      ? [{ id: 0, title: '', body: '', image: fallback, video, url: '', visible: true }]
      : []
  const [active, setActive] = useState(0)
  const [paused, setPaused] = useState(reducedMotion)
  const videos = useRef<(HTMLVideoElement | null)[]>([])
  const count = slides.length
  const current = slides[Math.min(active, count - 1)]

  // Images advance on a timer; videos advance on `ended` (see onEnded below).
  useEffect(() => {
    if (count < 2 || paused || !current || current.video) return
    const timer = window.setTimeout(() => setActive((i) => (i + 1) % count), IMAGE_SECONDS * 1000)
    return () => window.clearTimeout(timer)
  }, [active, count, paused, current])

  // Only the visible video plays.
  useEffect(() => {
    videos.current.forEach((video, i) => {
      if (!video) return
      if (i === active && !paused) {
        void video.play().catch(() => undefined)
      } else {
        video.pause()
        if (i !== active) video.currentTime = 0
      }
    })
  }, [active, paused, count])

  if (!count) {
    return <img src={fallback} alt="" {...highPriority} width="1536" height="744" />
  }

  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  return (
    <>
      <div className="kh-hero-media">
        {slides.map((slide, i) => {
          const shown = i === active
          return (
            <div
              key={slide.id}
              className={`kh-hero-slide${shown ? ' is-active' : ''}`}
              aria-hidden={!shown}
            >
              {slide.video ? (
                <video
                  ref={(el) => {
                    videos.current[i] = el
                  }}
                  src={slide.video}
                  poster={slide.image ?? undefined}
                  muted
                  playsInline
                  loop={count === 1}
                  preload={i === 0 ? 'auto' : 'metadata'}
                  onEnded={() => setActive((n) => (n + 1) % count)}
                />
              ) : (
                <img
                  src={slide.image!}
                  alt={slide.title}
                  width="1536"
                  height="744"
                  {...(i === 0 ? highPriority : { loading: 'lazy' as const })}
                />
              )}
            </div>
          )
        })}
      </div>
      {(count > 1 || current?.video) && (
        <div className="kh-hero-controls">
          {count > 1 &&
            slides.map((slide, i) => (
              <button
                key={slide.id}
                type="button"
                className={`kh-hero-dot${i === active ? ' is-active' : ''}`}
                aria-label={tr(`الشريحة ${i + 1} من ${count}`, `Slide ${i + 1} of ${count}`)}
                aria-current={i === active}
                onClick={() => setActive(i)}
              />
            ))}
          <button
            type="button"
            className="kh-hero-pause"
            aria-label={paused ? tr('تشغيل', 'Play') : tr('إيقاف مؤقت', 'Pause')}
            onClick={() => setPaused((p) => !p)}
          >
            {paused ? <Play size={14} /> : <Pause size={14} />}
          </button>
        </div>
      )}
    </>
  )
}
