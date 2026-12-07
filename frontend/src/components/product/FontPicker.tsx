import { Check, ChevronDown } from 'lucide-react'
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react'
import { cx } from '@/lib/format'
import { ENGRAVING_FONTS, engravingFont, fontFor, type EngravingStyle } from '@/lib/nameplate'
import { useLang } from '@/lib/useLang'

const OFFERED = ENGRAVING_FONTS.filter((f) => !('hidden' in f && f.hidden))
const ARABIC = OFFERED.filter((f) => f.group === 'ar')
const LATIN = OFFERED.filter((f) => f.group === 'en')

/**
 * The lettering picker: a closed field showing the chosen script and its typeface, opening
 * on a list where every script writes the visitor's name in itself (the Arabic scripts),
 * then the Latin typefaces in a row. A listbox, so arrow keys, Enter and Escape work.
 */
export function FontPicker({
  value,
  onChange,
  sample,
  labelId,
}: {
  value: EngravingStyle
  onChange: (style: EngravingStyle) => void
  sample: string
  labelId: string
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const id = useId()
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState<EngravingStyle>(value)
  const root = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const list = useRef<HTMLDivElement>(null)
  const chosen = engravingFont(value)
  const optionId = (style: string) => `${id}-${style}`

  useEffect(() => {
    if (!open) return
    list.current?.focus()
    const close = (event: PointerEvent) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', close)
    return () => document.removeEventListener('pointerdown', close)
  }, [open])

  useEffect(() => {
    if (open) document.getElementById(optionId(active))?.scrollIntoView({ block: 'nearest' })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, open])

  /** Opening starts on the chosen lettering. */
  function openList() {
    setActive(value)
    setOpen(true)
  }

  function choose(style: EngravingStyle) {
    onChange(style)
    setOpen(false)
    trigger.current?.focus()
  }

  function onListKey(event: KeyboardEvent) {
    const order = OFFERED.map((f) => f.id as EngravingStyle)
    const at = order.indexOf(active)
    const move = (to: number) => {
      event.preventDefault()
      setActive(order[(to + order.length) % order.length])
    }
    if (event.key === 'ArrowDown') move(at + 1)
    else if (event.key === 'ArrowUp') move(at - 1)
    else if (event.key === 'Home') move(0)
    else if (event.key === 'End') move(order.length - 1)
    else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      choose(active)
    } else if (event.key === 'Escape') {
      event.preventDefault()
      setOpen(false)
      trigger.current?.focus()
    } else if (event.key === 'Tab') setOpen(false)
  }

  const option = (font: (typeof OFFERED)[number], latin: boolean) => {
    const style = font.id as EngravingStyle
    const selected = style === value
    const text = latin ? font.font : sample
    const set = fontFor(style, text)
    return (
      <div
        key={font.id}
        id={optionId(font.id)}
        role="option"
        aria-selected={selected}
        className={cx('font-picker-option', active === style && 'is-active')}
        onPointerMove={() => setActive(style)}
        onClick={() => choose(style)}
      >
        {latin ? (
          <span
            className="font-picker-sample"
            dir="ltr"
            style={{ fontFamily: set.family, fontWeight: 500 }}
          >
            {font.font}
          </span>
        ) : (
          <>
            <span className="font-picker-label">
              <span>{lang === 'ar' ? font.ar : font.en}</span>
              {/* The typeface's own (Latin) name only on English pages: Arabic pages stay Arabic. */}
              {lang === 'en' && <small dir="ltr">{font.font}</small>}
            </span>
            <span
              className="font-picker-sample"
              dir="auto"
              style={{ fontFamily: set.family, fontWeight: set.weight, lineHeight: set.leading }}
            >
              {text}
            </span>
          </>
        )}
        <Check className="font-picker-check" size={20} aria-hidden="true" />
      </div>
    )
  }

  return (
    <div className="font-picker" ref={root}>
      <button
        ref={trigger}
        type="button"
        className="field font-picker-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? `${id}-list` : undefined}
        aria-labelledby={`${labelId} ${id}-value`}
        onClick={() => (open ? setOpen(false) : openList())}
        onKeyDown={(event) => {
          if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
            event.preventDefault()
            openList()
          }
        }}
      >
        <span id={`${id}-value`} className="font-picker-value">
          <span>{lang === 'ar' ? chosen.ar : chosen.en}</span>
          {chosen.group === 'ar' && lang === 'en' && (
            <small dir="ltr" lang="en">
              {chosen.font}
            </small>
          )}
        </span>
        <ChevronDown className="font-picker-chevron" size={20} aria-hidden="true" />
      </button>
      {open && (
        <div
          ref={list}
          id={`${id}-list`}
          className="font-picker-panel"
          role="listbox"
          tabIndex={-1}
          aria-labelledby={labelId}
          aria-activedescendant={optionId(active)}
          onKeyDown={onListKey}
        >
          <div role="group" aria-labelledby={`${id}-ar`}>
            <p id={`${id}-ar`} className="font-picker-group">
              {tr('الخطوط العربية', 'Arabic scripts')}
            </p>
            {ARABIC.map((font) => option(font, false))}
          </div>
          <div role="group" aria-labelledby={`${id}-en`} className="font-picker-latin">
            <p id={`${id}-en`} className="font-picker-group" lang="en">
              English
            </p>
            <div>{LATIN.map((font) => option(font, true))}</div>
          </div>
        </div>
      )}
    </div>
  )
}
