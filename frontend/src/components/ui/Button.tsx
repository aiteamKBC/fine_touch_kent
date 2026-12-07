import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode } from 'react'
import { Link, type LinkProps } from 'react-router-dom'
import { cx } from '@/lib/format'

type Variant = 'primary' | 'secondary'
// Literal class names: Tailwind only keeps component classes it can find in the source.
const VARIANT: Record<Variant, string> = { primary: 'btn-primary', secondary: 'btn-secondary' }
const cls = (variant: Variant, className?: string) => cx('btn', VARIANT[variant], className)

export function Button({
  variant = 'primary',
  className,
  type = 'button',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button type={type} className={cls(variant, className)} {...props} />
}

export function ButtonLink({
  variant = 'primary',
  className,
  ...props
}: LinkProps & { variant?: Variant }) {
  return <Link className={cls(variant, className)} {...props} />
}

export function ButtonAnchor({
  variant = 'secondary',
  className,
  children,
  ...props
}: AnchorHTMLAttributes<HTMLAnchorElement> & { variant?: Variant; children: ReactNode }) {
  return (
    <a className={cls(variant, className)} {...props}>
      {children}
    </a>
  )
}
