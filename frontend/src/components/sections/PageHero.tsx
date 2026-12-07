import type { ReactNode } from 'react'
import type { ImagePayload } from '@/lib/types'

/** Short page hero (50vh) with an optional lifestyle photo (spec §9.2). */
export function PageHero({
  title,
  body,
  eyebrow,
  photo,
  children,
  beforeTitle,
}: {
  title: string
  body?: string
  eyebrow?: ReactNode
  photo?: ImagePayload | null
  children?: ReactNode
  beforeTitle?: ReactNode
}) {
  return (
    <section className="relative isolate flex min-h-[50vh] items-end overflow-hidden border-b border-line pt-32">
      {photo ? (
        <>
          <img
            src={photo.renditions.large ?? photo.src}
            srcSet={photo.srcset}
            sizes="100vw"
            alt={photo.alt}
            className="absolute inset-0 -z-20 h-full w-full object-cover"
          />
          <div
            aria-hidden="true"
            className="via-bg/60 absolute inset-0 -z-10 bg-gradient-to-t from-bg to-transparent"
          />
        </>
      ) : (
        <div
          aria-hidden="true"
          className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_70%_90%_at_50%_0%,var(--surface)_0%,var(--bg)_70%)]"
        />
      )}
      <div className="container-k pb-14 lg:pb-20">
        {beforeTitle}
        {eyebrow && <div className="t-eyebrow mb-4 text-gold-text">{eyebrow}</div>}
        <h1 className="t-h1 max-w-[20ch]">{title}</h1>
        {body && <p className="mt-5 max-w-[56ch] text-fg-muted">{body}</p>}
        {children}
      </div>
    </section>
  )
}
