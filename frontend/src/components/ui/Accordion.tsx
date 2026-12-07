import { ChevronDown } from 'lucide-react'
import { useId, useState, type ReactNode } from 'react'
import { cx } from '@/lib/format'

export function AccordionItem({
  title,
  children,
  defaultOpen = false,
}: {
  title: string
  children: ReactNode
  defaultOpen?: boolean
}) {
  const [open, setOpen] = useState(defaultOpen)
  const id = useId()
  return (
    <div className="border-b border-line">
      <h3>
        <button
          type="button"
          aria-expanded={open}
          aria-controls={id}
          onClick={() => setOpen((o) => !o)}
          className="flex min-h-[56px] w-full items-center justify-between gap-4 text-start text-[1rem] font-semibold"
        >
          {title}
          <ChevronDown
            size={18}
            strokeWidth={1.25}
            aria-hidden="true"
            className={cx(
              'shrink-0 text-gold transition-transform duration-300',
              open && 'rotate-180',
            )}
          />
        </button>
      </h3>
      <div id={id} role="region" hidden={!open} className="pb-6 text-fg-muted">
        {children}
      </div>
    </div>
  )
}
