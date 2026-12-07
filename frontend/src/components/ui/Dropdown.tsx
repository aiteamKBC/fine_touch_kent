import { useCallback, useEffect, useId, useRef, useState, type ReactNode, type RefObject } from 'react'
import { cx } from '@/lib/format'

/** Closes an open popover on Escape (focus back to its button) or a press outside it. */
export function useDismiss(
  open: boolean,
  close: () => void,
  root: RefObject<HTMLElement | null>,
  button?: RefObject<HTMLElement | null>,
) {
  useEffect(() => {
    if (!open) return
    const onPointer = (event: PointerEvent) => {
      if (!root.current?.contains(event.target as Node)) close()
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      close()
      button?.current?.focus()
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open, close, root, button])
}

/** A button that opens a small panel of links or options below it. */
export function Dropdown({
  label,
  children,
  className,
  buttonClassName,
  panelClassName,
  ariaLabel,
}: {
  label: ReactNode
  children: (close: () => void) => ReactNode
  className?: string
  buttonClassName?: string
  panelClassName?: string
  ariaLabel?: string
}) {
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const id = useId()
  const close = useCallback(() => setOpen(false), [])
  useDismiss(open, close, root, button)
  return (
    <div ref={root} className={cx('k-dropdown', className)}>
      <button
        ref={button}
        type="button"
        className={buttonClassName}
        aria-expanded={open}
        aria-controls={id}
        aria-label={ariaLabel}
        onClick={() => setOpen((o) => !o)}
      >
        {label}
      </button>
      {open && (
        <div id={id} className={cx('k-dropdown-panel', panelClassName)}>
          {children(close)}
        </div>
      )}
    </div>
  )
}
