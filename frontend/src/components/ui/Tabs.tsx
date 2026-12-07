import { useRef, type KeyboardEvent } from 'react'
import { cx } from '@/lib/format'

export type TabItem = { value: string; label: string }

/**
 * Pill tabs (spec §7.3, §13.3): role="tablist", roving tabindex, arrow keys follow
 * the reading direction (Left/Right swap in RTL), Home/End jump to the ends.
 */
export function Tabs({
  items,
  value,
  onChange,
  label,
  controls,
  className,
}: {
  items: TabItem[]
  value: string
  onChange: (value: string) => void
  label: string
  controls?: string
  className?: string
}) {
  const refs = useRef<(HTMLButtonElement | null)[]>([])

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const index = items.findIndex((i) => i.value === value)
    const rtl = getComputedStyle(event.currentTarget).direction === 'rtl'
    const step = { ArrowRight: rtl ? -1 : 1, ArrowLeft: rtl ? 1 : -1 } as Record<string, number>
    let next = -1
    if (event.key in step) next = (index + step[event.key] + items.length) % items.length
    if (event.key === 'Home') next = 0
    if (event.key === 'End') next = items.length - 1
    if (next < 0) return
    event.preventDefault()
    onChange(items[next].value)
    refs.current[next]?.focus()
  }

  return (
    <div
      role="tablist"
      aria-label={label}
      onKeyDown={onKeyDown}
      className={cx('-mx-1 flex gap-2 overflow-x-auto px-1 py-1 [scrollbar-width:none]', className)}
    >
      {items.map((item, i) => {
        const selected = item.value === value
        return (
          <button
            key={item.value}
            ref={(el) => {
              refs.current[i] = el
            }}
            type="button"
            role="tab"
            aria-selected={selected}
            aria-controls={controls}
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(item.value)}
            className={cx(
              'min-h-[40px] shrink-0 rounded-full border px-5 text-sm transition-colors',
              selected
                ? 'border-gold bg-gold text-bg'
                : 'border-line text-fg-muted hover:border-line-strong hover:text-fg',
            )}
          >
            {item.label}
          </button>
        )
      })}
    </div>
  )
}
