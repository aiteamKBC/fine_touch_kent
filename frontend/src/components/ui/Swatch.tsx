import type { Finish } from '@/lib/types'
import { cx } from '@/lib/format'

/** Finish swatch: a circle in the finish colour (or texture), named for screen readers. */
export function SwatchDot({ finish, size = 10 }: { finish: Finish; size?: number }) {
  return (
    <span
      title={finish.name}
      className="inline-block rounded-full border border-line-strong"
      style={{
        width: size,
        height: size,
        background: finish.swatch_image
          ? `center/cover url(${finish.swatch_image})`
          : finish.swatch_hex,
      }}
    />
  )
}

export function SwatchButton({
  finish,
  selected,
  onSelect,
}: {
  finish: Finish
  selected: boolean
  onSelect: () => void
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={selected}
      aria-label={finish.name}
      title={finish.name}
      className={cx(
        'grid h-11 w-11 place-items-center rounded-full border transition-colors',
        selected ? 'border-gold' : 'border-transparent hover:border-line-strong',
      )}
    >
      <SwatchDot finish={finish} size={28} />
    </button>
  )
}

/** Up to three dots, then "+n" (spec §9.1). */
export function SwatchRow({ finishes }: { finishes: Finish[] }) {
  if (finishes.length === 0) return null
  const shown = finishes.slice(0, 3)
  const extra = finishes.length - shown.length
  return (
    <span
      className="flex items-center justify-center gap-1.5"
      aria-label={finishes
        .map((f) => f.name)
        .join(finishes.some((f) => /[؀-ۿ]/.test(f.name)) ? '، ' : ', ')}
    >
      {shown.map((f) => (
        <SwatchDot key={f.slug} finish={f} />
      ))}
      {extra > 0 && <span className="num text-xs text-fg-muted">+{extra}</span>}
    </span>
  )
}
