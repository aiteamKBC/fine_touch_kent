import { AnimatePresence, m, useReducedMotion } from 'framer-motion'
import { X } from 'lucide-react'
import { useEffect, useId, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { cx } from '@/lib/format'

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/** Dialog with focus trap, Esc to close, scroll lock and focus restore (spec §13.3). */
export function Modal({
  open,
  onClose,
  title,
  description,
  footer,
  children,
  size = 'md',
  bare = false,
}: {
  open: boolean
  onClose: () => void
  title: string
  /** A line under the title. */
  description?: ReactNode
  /** Actions under a divider, always in view while the body scrolls. */
  footer?: ReactNode
  children: ReactNode
  size?: 'md' | 'full'
  bare?: boolean
}) {
  const { t } = useTranslation()
  const titleId = useId()
  const panel = useRef<HTMLDivElement>(null)
  const reduce = useReducedMotion()

  useEffect(() => {
    if (!open) return
    const previous = document.activeElement as HTMLElement | null
    const { overflow } = document.body.style
    document.body.style.overflow = 'hidden'
    const frame = requestAnimationFrame(() => {
      const first =
        panel.current?.querySelector<HTMLElement>('[data-autofocus]') ??
        panel.current?.querySelector<HTMLElement>(FOCUSABLE)
      first?.focus()
    })
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose()
      }
      if (e.key !== 'Tab' || !panel.current) return
      const nodes = [...panel.current.querySelectorAll<HTMLElement>(FOCUSABLE)]
      if (nodes.length === 0) return
      const [first, last] = [nodes[0], nodes[nodes.length - 1]]
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => {
      cancelAnimationFrame(frame)
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = overflow
      previous?.focus?.()
    }
  }, [open, onClose])

  return createPortal(
    <AnimatePresence>
      {open && (
        <m.div
          className="kent-modal-layer fixed inset-0 z-50 flex items-end justify-center sm:items-center"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: reduce ? 0 : 0.3 }}
        >
          <div className="kent-modal-backdrop absolute inset-0" onClick={onClose} aria-hidden="true" />
          <m.div
            ref={panel}
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            initial={reduce ? false : { y: 16, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={reduce ? undefined : { y: 16, opacity: 0 }}
            transition={{ duration: 0.4, ease: [0.2, 0.7, 0.2, 1] }}
            className={cx(
              'kent-modal relative w-full text-fg',
              size === 'full' ? 'kent-modal-full h-full max-h-none overflow-y-auto' : 'kent-modal-card',
              bare && 'is-bare',
            )}
          >
            {bare ? (
              <h2 id={titleId} className="sr-only">
                {title}
              </h2>
            ) : (
              <header className="kent-modal-head">
                <h2 id={titleId} className="kent-modal-title">
                  {title}
                </h2>
                {description && <p className="kent-modal-desc">{description}</p>}
              </header>
            )}
            <button
              type="button"
              onClick={onClose}
              className="kent-modal-close"
              aria-label={t('cta.close')}
            >
              <X size={22} strokeWidth={1.5} />
            </button>
            {bare ? children : <div className="kent-modal-body">{children}</div>}
            {footer && !bare && <footer className="kent-modal-foot">{footer}</footer>}
          </m.div>
        </m.div>
      )}
    </AnimatePresence>,
    document.body,
  )
}
