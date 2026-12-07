import { UserCog } from 'lucide-react'
import { cx } from '@/lib/format'
import { useLang } from '@/lib/useLang'
import { ADMIN_URL, DEMO_MODE } from '@/stores/preview'

/**
 * One navbar icon that switches straight from the customer site to the Django admin, until
 * sign-in exists. The admin's own “preview site” link switches back. Preview only.
 */
export function ViewSwitch({ className }: { className?: string }) {
  const lang = useLang()
  const label = lang === 'ar' ? 'التبديل إلى لوحة الإدارة' : 'Switch to the admin'
  if (!DEMO_MODE) return null
  return (
    <a
      href={ADMIN_URL}
      className={cx('site-icon-button', className)}
      aria-label={label}
      title={label}
    >
      <UserCog size={22} strokeWidth={1.4} aria-hidden="true" />
    </a>
  )
}
