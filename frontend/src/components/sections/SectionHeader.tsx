import type { ReactNode } from 'react'
import { Reveal } from '@/components/ui/Reveal'

/** Headline at the start, short paragraph beside it (spec §7.5). */
export function SectionHeader({
  id,
  title,
  children,
}: {
  id: string
  title: string
  children?: ReactNode
}) {
  return (
    <Reveal className="grid gap-6 lg:grid-cols-12 lg:items-end">
      <h2 id={id} className="t-h1 lg:col-span-6">
        {title}
      </h2>
      {children && (
        <div className="max-w-[46ch] text-fg-muted lg:col-span-5 lg:col-start-8">{children}</div>
      )}
    </Reveal>
  )
}
