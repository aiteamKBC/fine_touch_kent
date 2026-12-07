import { animate, useInView, useReducedMotion } from 'framer-motion'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useSettings } from '@/lib/queries'

const isPlaceholder = (v: string) => /\[[A-Z_]+\]/.test(v)

/** Counts up once when visible; keeps any prefix/suffix such as "+" (spec §9.1 · 6). */
function CountUp({ value }: { value: string }) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true, margin: '0px 0px -15% 0px' })
  const reduce = useReducedMotion()
  const match = value.match(/^(\D*)(\d[\d,]*)(.*)$/)
  const target = match ? Number(match[2].replace(/,/g, '')) : null
  const [shown, setShown] = useState(
    target === null || reduce ? value : `${match?.[1]}0${match?.[3]}`,
  )

  useEffect(() => {
    if (!inView || target === null || reduce || !match) return
    const controls = animate(0, target, {
      duration: 1.6,
      ease: [0.2, 0.7, 0.2, 1],
      onUpdate: (n) => setShown(`${match[1]}${Math.round(n).toLocaleString('en')}${match[3]}`),
    })
    return () => controls.stop()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inView])

  return (
    <span ref={ref} className="num" dir="ltr">
      <span aria-hidden="true">{shown}</span>
      <span className="sr-only">{value}</span>
    </span>
  )
}

export function TrustStats() {
  const { t } = useTranslation()
  const { data } = useSettings()
  // Stats still holding a [PLACEHOLDER] value stay hidden until the client fills them in.
  const stats = data?.trust_stats.filter((s) => !isPlaceholder(s.value)) ?? []
  return (
    <section className="section border-t border-line" aria-labelledby="trust-title">
      <div className="container-k">
        <h2 id="trust-title" className="sr-only">
          {t('trust.title')}
        </h2>
        {stats.length > 0 && (
          <dl className="flex flex-wrap justify-center gap-y-12">
            {stats.map((s) => (
              <div
                key={s.label}
                className="flex w-1/2 flex-col items-center gap-3 border-line text-center lg:w-1/4 lg:border-s lg:first:border-s-0"
              >
                <dt className="order-2 max-w-[18ch] text-sm text-fg-muted">{s.label}</dt>
                <dd className="t-display order-1 text-gold">
                  <CountUp value={s.value} />
                </dd>
              </div>
            ))}
          </dl>
        )}
        <p className="mx-auto mt-16 max-w-[52ch] text-center font-body text-[1.375rem] leading-[1.6]">
          {t('trust.line')}
        </p>
      </div>
    </section>
  )
}
