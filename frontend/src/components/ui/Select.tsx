import {
  Children,
  forwardRef,
  isValidElement,
  useEffect,
  useId,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
  type SelectHTMLAttributes,
} from 'react'
import { createPortal } from 'react-dom'
import { Check, ChevronDown } from 'lucide-react'
import { cx } from '@/lib/format'

type Option = { value: string; label: string; disabled: boolean }
type PanelPosition = {
  top?: number
  bottom?: number
  left: number
  width: number
  maxHeight: number
  direction: 'rtl' | 'ltr'
}
function optionsFrom(children: ReactNode, disabled = false): Option[] {
  const result: Option[] = []
  Children.forEach(children, (child) => {
    if (!isValidElement(child)) return
    const props = child.props as {
      value?: string | number
      children?: ReactNode
      disabled?: boolean
      label?: string
    }
    if (child.type === 'option') {
      const label = props.label ?? Children.toArray(props.children).join('')
      result.push({
        value: String(props.value ?? label),
        label,
        disabled: disabled || !!props.disabled,
      })
    } else result.push(...optionsFrom(props.children, disabled || !!props.disabled))
  })
  return result
}

/** Styled single select; native form value, registration and validation are retained. */
export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(
  function Select(
    { children, className, value, defaultValue, id, onChange, onInvalid, onFocus, ...props },
    forwardedRef,
  ) {
    const autoId = useId()
    const controlId = id ?? autoId
    const listId = `${controlId}-options`
    const native = useRef<HTMLSelectElement | null>(null)
    const button = useRef<HTMLButtonElement>(null)
    const panel = useRef<HTMLDivElement>(null)
    const options = useMemo(() => optionsFrom(children), [children])
    const [local, setLocal] = useState(String(defaultValue ?? options[0]?.value ?? ''))
    const selected = String(value ?? local)
    const selectedIndex = options.findIndex((o) => o.value === selected)
    const [open, setOpen] = useState(false)
    const [active, setActive] = useState(0)
    const [invalid, setInvalid] = useState('')
    const [position, setPosition] = useState<PanelPosition>({
      top: 0,
      left: 0,
      width: 0,
      maxHeight: 300,
      direction: 'rtl',
    })
    const search = useRef({ text: '', time: 0 })
    const enabled = options.map((o, i) => (o.disabled ? -1 : i)).filter((i) => i !== -1)
    const reveal = () => {
      setActive(
        selectedIndex >= 0 && !options[selectedIndex].disabled ? selectedIndex : (enabled[0] ?? 0),
      )
      setOpen(true)
    }
    const choose = (index: number) => {
      const option = options[index]
      if (!option || option.disabled || !native.current) return
      native.current.value = option.value
      native.current.dispatchEvent(new Event('change', { bubbles: true }))
      setInvalid('')
      setOpen(false)
      button.current?.focus()
    }
    useLayoutEffect(() => {
      if (!open) return
      const place = () => {
        const rect = button.current?.getBoundingClientRect()
        if (!rect) return
        const below = window.innerHeight - rect.bottom - 16
        const above = rect.top - 16
        const up = below < Math.min(260, options.length * 52 + 16) && above > below
        const height = Math.min(360, Math.max(80, up ? above : below), options.length * 64 + 16)
        const width = Math.min(Math.max(rect.width, 240), window.innerWidth - 24)
        const direction = getComputedStyle(button.current!).direction as 'rtl' | 'ltr'
        setPosition({
          top: up ? undefined : rect.bottom + 8,
          bottom: up ? window.innerHeight - rect.top + 8 : undefined,
          left: Math.max(
            12,
            Math.min(
              direction === 'rtl' ? rect.right - width : rect.left,
              window.innerWidth - width - 12,
            ),
          ),
          width,
          maxHeight: height,
          direction,
        })
      }
      place()
      window.addEventListener('resize', place)
      window.addEventListener('scroll', place, true)
      return () => {
        window.removeEventListener('resize', place)
        window.removeEventListener('scroll', place, true)
      }
    }, [open, options.length])
    useEffect(() => {
      if (!open) return
      const outside = (event: PointerEvent) => {
        const target = event.target as Node
        if (!button.current?.contains(target) && !panel.current?.contains(target)) setOpen(false)
      }
      document.addEventListener('pointerdown', outside)
      return () => document.removeEventListener('pointerdown', outside)
    }, [open])
    useEffect(() => {
      if (open) document.getElementById(`${listId}-${active}`)?.scrollIntoView({ block: 'nearest' })
    }, [active, open, listId])
    useEffect(() => {
      const form = native.current?.form
      const reset = () => {
        setLocal(String(defaultValue ?? options[0]?.value ?? ''))
        setInvalid('')
        setOpen(false)
      }
      form?.addEventListener('reset', reset)
      return () => form?.removeEventListener('reset', reset)
    }, [defaultValue, options])
    return (
      <span className="kent-select">
        <select
          {...props}
          id={`${controlId}-native`}
          className="kent-select-native"
          tabIndex={-1}
          aria-hidden="true"
          value={value}
          defaultValue={defaultValue}
          ref={(node) => {
            native.current = node
            if (typeof forwardedRef === 'function') forwardedRef(node)
            else if (forwardedRef) forwardedRef.current = node
          }}
          onChange={(event) => {
            setLocal(event.target.value)
            setInvalid('')
            onChange?.(event)
          }}
          onFocus={(event) => {
            button.current?.focus()
            onFocus?.(event)
          }}
          onInvalid={(event) => {
            event.preventDefault()
            setInvalid(event.currentTarget.validationMessage)
            button.current?.focus()
            onInvalid?.(event)
          }}
        >
          {children}
        </select>
        <button
          ref={button}
          id={controlId}
          type="button"
          role="combobox"
          className={cx('kent-select-trigger', className)}
          disabled={props.disabled}
          aria-expanded={open}
          aria-controls={listId}
          aria-haspopup="listbox"
          aria-activedescendant={open ? `${listId}-${active}` : undefined}
          aria-label={props['aria-label']}
          aria-labelledby={props['aria-labelledby']}
          aria-required={props.required || props['aria-required']}
          aria-invalid={!!invalid || props['aria-invalid']}
          aria-describedby={
            [props['aria-describedby'], invalid ? `${controlId}-invalid` : '']
              .filter(Boolean)
              .join(' ') || undefined
          }
          onClick={() => (open ? setOpen(false) : reveal())}
          onBlur={() => {
            setOpen(false)
            native.current?.dispatchEvent(new FocusEvent('focusout', { bubbles: true }))
          }}
          onKeyDown={(event) => {
            if (event.key === 'Tab') {
              setOpen(false)
              return
            }
            if (event.key === 'Escape') {
              event.preventDefault()
              event.stopPropagation()
              setOpen(false)
              return
            }
            if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) {
              event.preventDefault()
              if (!open) {
                reveal()
                return
              }
              const next =
                event.key === 'Home'
                  ? enabled[0]
                  : event.key === 'End'
                    ? enabled.at(-1)
                    : enabled[
                        (enabled.indexOf(active) +
                          (event.key === 'ArrowDown' ? 1 : -1) +
                          enabled.length) %
                          enabled.length
                      ]
              if (next !== undefined) setActive(next)
              return
            }
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault()
              if (open) choose(active)
              else reveal()
              return
            }
            if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
              event.preventDefault()
              const now = Date.now()
              search.current.text =
                now - search.current.time > 700 ? event.key : search.current.text + event.key
              search.current.time = now
              const found = options.findIndex(
                (o) =>
                  !o.disabled &&
                  o.label.toLocaleLowerCase().startsWith(search.current.text.toLocaleLowerCase()),
              )
              if (found >= 0) {
                setOpen(true)
                setActive(found)
              }
            }
          }}
        >
          <span>{options[selectedIndex]?.label ?? options[0]?.label ?? ''}</span>
          <ChevronDown size={22} strokeWidth={1.8} aria-hidden="true" />
        </button>
        {invalid && (
          <span id={`${controlId}-invalid`} className="kent-select-error" role="alert">
            {invalid}
          </span>
        )}
        {open &&
          createPortal(
            <div
              ref={panel}
              id={listId}
              role="listbox"
              className="kent-select-panel"
              dir={position.direction}
              style={position}
              aria-label={props['aria-label']}
              onMouseDown={(event) => {
                if ((event.target as Element).closest('.kent-select-option')) event.preventDefault()
              }}
            >
              {options.map((option, index) => (
                <div
                  id={`${listId}-${index}`}
                  key={`${option.value}-${index}`}
                  role="option"
                  aria-selected={option.value === selected}
                  aria-disabled={option.disabled || undefined}
                  className={cx(
                    'kent-select-option',
                    option.value === selected && 'is-selected',
                    index === active && 'is-active',
                    option.disabled && 'is-disabled',
                  )}
                  onPointerMove={() => {
                    if (!option.disabled) setActive(index)
                  }}
                  onClick={() => choose(index)}
                >
                  <span>{option.label}</span>
                  <Check
                    size={23}
                    strokeWidth={1.8}
                    aria-hidden="true"
                    className={option.value === selected ? '' : 'is-hidden'}
                  />
                </div>
              ))}
            </div>,
            document.body,
          )}
      </span>
    )
  },
)
