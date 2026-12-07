import { Select } from '@/components/ui/Select'
import {
  forwardRef,
  useId,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from 'react'
import { useTranslation } from 'react-i18next'
import { cx } from '@/lib/format'

type Common = { label: string; error?: string; optional?: boolean; hint?: ReactNode }

function Shell({
  id,
  label,
  error,
  optional,
  hint,
  children,
}: Common & { id: string; children: ReactNode }) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="field-label text-sm text-fg">
        {label}
        {optional ? (
          <span className="ms-2 text-fg-muted">({t('quote.optional')})</span>
        ) : (
          <span className="ms-1 text-gold-text" aria-hidden="true">
            *
          </span>
        )}
      </label>
      {children}
      {hint && !error && (
        <p id={`${id}-hint`} className="t-small text-fg-muted">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="t-small text-danger">
          {error}
        </p>
      )}
    </div>
  )
}

const describedBy = (id: string, error?: string, hint?: ReactNode) =>
  error ? `${id}-error` : hint ? `${id}-hint` : undefined

export const TextField = forwardRef<
  HTMLInputElement,
  Common & InputHTMLAttributes<HTMLInputElement>
>(function TextField({ label, error, optional, hint, className, id, ...props }, ref) {
  const auto = useId()
  const fid = id ?? auto
  return (
    <Shell id={fid} label={label} error={error} optional={optional} hint={hint}>
      <input
        ref={ref}
        id={fid}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fid, error, hint)}
        aria-required={!optional || undefined}
        className={cx('field', className)}
        {...props}
      />
    </Shell>
  )
})

export const TextArea = forwardRef<
  HTMLTextAreaElement,
  Common & TextareaHTMLAttributes<HTMLTextAreaElement>
>(function TextArea({ label, error, optional, hint, className, id, ...props }, ref) {
  const auto = useId()
  const fid = id ?? auto
  return (
    <Shell id={fid} label={label} error={error} optional={optional} hint={hint}>
      <textarea
        ref={ref}
        id={fid}
        rows={4}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fid, error, hint)}
        className={cx('field resize-y', className)}
        {...props}
      />
    </Shell>
  )
})

export const SelectField = forwardRef<
  HTMLSelectElement,
  Common & SelectHTMLAttributes<HTMLSelectElement> & { options: { value: string; label: string }[] }
>(function SelectField({ label, error, optional, hint, options, className, id, ...props }, ref) {
  const auto = useId()
  const fid = id ?? auto
  return (
    <Shell id={fid} label={label} error={error} optional={optional} hint={hint}>
      <Select
        ref={ref}
        id={fid}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fid, error, hint)}
        className={cx('field appearance-none bg-[length:12px] bg-no-repeat', className)}
        {...props}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </Select>
    </Shell>
  )
})
