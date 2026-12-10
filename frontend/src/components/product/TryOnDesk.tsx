import { Camera, Download, ImagePlus, RotateCcw } from 'lucide-react'
import { useEffect, useId, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'
import { Modal } from '@/components/ui/Modal'
import { apiGet, apiPost, errorDetail, fieldErrors } from '@/lib/api'
import { useSettings } from '@/lib/queries'
import type { Finish, TryOnStatus } from '@/lib/types'
import { useLang } from '@/lib/useLang'
import '@/styles/tryon.css'

type Point = [number, number]
type Step = 'photo' | 'corners' | 'waiting' | 'done' | 'error'

const POLL_MS = 3000
const GIVE_UP_MS = 6 * 60 * 1000

/**
 * "Try it on your desk": the customer uploads a desk photo, taps the four corners of the desk
 * top and gives its width; the server renders the set onto the photo with Blender (apps/tryon).
 * Shown for products with a 3D model when the server has it set up (always in development, so it
 * can be tried before Blender is installed: the request then reports "not set up").
 */
export function TryOnDeskButton({
  product,
  finish,
  className,
}: {
  product: { slug: string; name: string; model_3d?: string | null }
  finish: Finish | null
  className?: string
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data: settings } = useSettings()
  const [open, setOpen] = useState(false)
  const enabled = settings?.site.features?.try_on || import.meta.env.DEV
  if (!product.model_3d || !enabled) return null
  return (
    <>
      <button type="button" className={className} onClick={() => setOpen(true)}>
        <Camera size={18} strokeWidth={1.5} aria-hidden="true" />
        {tr('جرّبه على مكتبك', 'Try it on your desk')}
      </button>
      {open && (
        <TryOnDialog product={product} finish={finish} onClose={() => setOpen(false)} />
      )}
    </>
  )
}

function TryOnDialog({
  product,
  finish,
  onClose,
}: {
  product: { slug: string; name: string }
  finish: Finish | null
  onClose: () => void
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const ids = useId()
  const [step, setStep] = useState<Step>('photo')
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [points, setPoints] = useState<Point[]>([])
  const [width, setWidth] = useState('160')
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<TryOnStatus | null>(null)
  const [busy, setBusy] = useState(false)
  const frame = useRef<HTMLDivElement>(null)
  const drag = useRef<number | null>(null)

  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview)
  }, [preview])

  // Poll the render until it finishes (or give up after a few minutes).
  useEffect(() => {
    if (step !== 'waiting' || !status) return
    let alive = true
    let timer = 0
    const started = Date.now()
    const tick = async () => {
      if (!alive) return
      try {
        const next = await apiGet<TryOnStatus>(`try-on/${status.id}/`, lang)
        if (!alive) return
        setStatus(next)
        if (next.status === 'done') return setStep('done')
        if (next.status === 'failed' || next.status === 'unavailable') {
          setError(next.message)
          return setStep('error')
        }
      } catch {
        /* a dropped poll is retried */
      }
      if (Date.now() - started > GIVE_UP_MS) {
        setError(tr('استغرق التجهيز وقتًا أطول من المتوقع. حاول مرة أخرى لاحقًا.', 'This is taking longer than expected. Please try again later.'))
        return setStep('error')
      }
      timer = window.setTimeout(tick, POLL_MS)
    }
    timer = window.setTimeout(tick, POLL_MS)
    return () => {
      alive = false
      window.clearTimeout(timer)
    }
    // status.id identifies the request; later status objects must not restart the loop.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step, status?.id, lang])

  const choose = (f: File | undefined) => {
    if (!f) return
    if (!f.type.startsWith('image/')) {
      setError(tr('اختر ملف صورة.', 'Choose an image file.'))
      return
    }
    if (preview) URL.revokeObjectURL(preview)
    setFile(f)
    setPreview(URL.createObjectURL(f))
    setPoints([])
    setError(null)
    setStep('corners')
  }

  const at = (e: PointerEvent): Point | null => {
    const box = frame.current?.getBoundingClientRect()
    if (!box) return null
    const clamp = (v: number) => Math.min(1, Math.max(0, v))
    return [clamp((e.clientX - box.left) / box.width), clamp((e.clientY - box.top) / box.height)]
  }
  const onFrameDown = (e: PointerEvent) => {
    if (points.length >= 4 || (e.target as HTMLElement).closest('.tryon-dot')) return
    const p = at(e)
    if (p) setPoints([...points, p])
  }
  const onDotDown = (i: number) => (e: PointerEvent<HTMLButtonElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId)
    drag.current = i
  }
  const onDotMove = (e: PointerEvent) => {
    if (drag.current === null) return
    const p = at(e)
    if (p) setPoints((all) => all.map((q, j) => (j === drag.current ? p : q)))
  }
  const onDotKey = (i: number) => (e: KeyboardEvent) => {
    const step = e.shiftKey ? 0.02 : 0.005
    const move: Record<string, Point> = {
      ArrowLeft: [-step, 0],
      ArrowRight: [step, 0],
      ArrowUp: [0, -step],
      ArrowDown: [0, step],
    }
    const d = move[e.key]
    if (!d) return
    e.preventDefault()
    setPoints((all) =>
      all.map((q, j) => (j === i ? [Math.min(1, Math.max(0, q[0] + d[0])), Math.min(1, Math.max(0, q[1] + d[1]))] : q)),
    )
  }

  // Draw the corners as a closed shape in the order they go around (like the server orders them).
  const ring = () => {
    if (points.length < 3) return points
    const cx = points.reduce((s, p) => s + p[0], 0) / points.length
    const cy = points.reduce((s, p) => s + p[1], 0) / points.length
    return [...points].sort((a, b) => Math.atan2(a[1] - cy, a[0] - cx) - Math.atan2(b[1] - cy, b[0] - cx))
  }

  const widthNum = Number(width)
  const widthOk = Number.isInteger(widthNum) && widthNum >= 40 && widthNum <= 400
  const submit = async () => {
    if (!file || points.length !== 4 || !widthOk) return
    setBusy(true)
    setError(null)
    const form = new FormData()
    form.append('product', product.slug)
    if (finish) form.append('finish', finish.slug)
    form.append('photo', file)
    form.append('corners', JSON.stringify(points.map(([x, y]) => [Number(x.toFixed(4)), Number(y.toFixed(4))])))
    form.append('desk_width_cm', String(widthNum))
    try {
      const created = await apiPost<TryOnStatus>('try-on/', form, lang)
      setStatus(created)
      if (created.status === 'unavailable' || created.status === 'failed') {
        setError(created.message)
        setStep('error')
      } else if (created.status === 'done') {
        setStep('done')
      } else {
        setStep('waiting')
      }
    } catch (err) {
      const fields = fieldErrors(err)
      setError(Object.values(fields)[0] ?? errorDetail(err) ?? tr('تعذّر إرسال الصورة. حاول مرة أخرى.', 'Could not send the photo. Please try again.'))
    } finally {
      setBusy(false)
    }
  }

  const restart = () => {
    setStep('photo')
    setStatus(null)
    setError(null)
    setPoints([])
  }

  const shape = ring()
  return (
    <Modal
      open
      onClose={onClose}
      title={tr('جرّب الطقم على مكتبك', 'Try the set on your desk')}
      description={
        finish
          ? `${product.name} · ${tr('التشطيب', 'Finish')}: ${finish.name}`
          : product.name
      }
      footer={
        step === 'corners' ? (
          <div className="tryon-actions">
            <button type="button" className="k-btn k-btn-outline" onClick={() => setPoints([])} disabled={!points.length}>
              <RotateCcw size={16} strokeWidth={1.5} aria-hidden="true" />
              {tr('أعد التحديد', 'Start over')}
            </button>
            <button
              type="button"
              className="k-btn k-btn-primary"
              onClick={submit}
              disabled={points.length !== 4 || !widthOk || busy}
            >
              {busy ? tr('جارٍ الإرسال…', 'Sending…') : tr('جهّز صورتي', 'Make my image')}
            </button>
          </div>
        ) : undefined
      }
    >
      {step === 'photo' && (
        <div className="tryon-step">
          <label htmlFor={`${ids}-file`} className="tryon-drop">
            <ImagePlus size={28} strokeWidth={1.25} aria-hidden="true" />
            <b>{tr('اختر صورة لمكتبك', 'Choose a photo of your desk')}</b>
            <span>
              {tr(
                'صوّر المكتب كاملًا من مكان جلوس الزائر أو من زاوية، بإضاءة جيدة، وسطحه ظاهر.',
                'Photograph the whole desk from the visitor’s chair or an angle, in good light, with its top visible.',
              )}
            </span>
          </label>
          <input
            id={`${ids}-file`}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            className="sr-only"
            onChange={(e) => choose(e.target.files?.[0])}
          />
          {error && <p className="tryon-error" role="alert">{error}</p>}
          <p className="tryon-note">
            {tr(
              'تُحفظ صورتك لدينا 7 أيام فقط ثم تُحذف، وقد تُرسل نسخة مصغّرة منها إلى خدمة ذكاء اصطناعي لتقدير الإضاءة.',
              'Your photo is kept for 7 days only, then deleted. A small copy may be sent to an AI service to estimate the lighting.',
            )}
          </p>
        </div>
      )}

      {step === 'corners' && preview && (
        <div className="tryon-step">
          <p className="tryon-hint" aria-live="polite">
            {points.length < 4
              ? tr(`اضغط على أركان سطح المكتب الأربعة (${points.length} من 4).`, `Tap the four corners of the desk top (${points.length} of 4).`)
              : tr('ممتاز. اسحب أي نقطة لضبطها، ثم اكتب عرض المكتب.', 'Good. Drag any point to adjust it, then enter the desk width.')}
          </p>
          <div
            ref={frame}
            className={`tryon-frame${points.length < 4 ? ' is-picking' : ''}`}
            onPointerDown={onFrameDown}
            onPointerMove={onDotMove}
            onPointerUp={() => (drag.current = null)}
          >
            <img src={preview} alt={tr('صورة مكتبك', 'Your desk photo')} draggable={false} />
            <svg viewBox="0 0 1 1" preserveAspectRatio="none" aria-hidden="true">
              {shape.length >= 2 && (
                <polygon points={shape.map((p) => p.join(',')).join(' ')} className={shape.length === 4 ? 'is-closed' : ''} />
              )}
            </svg>
            {points.map((p, i) => (
              <button
                key={i}
                type="button"
                className="tryon-dot"
                style={{ left: `${p[0] * 100}%`, top: `${p[1] * 100}%` }}
                aria-label={tr(`الركن ${i + 1}، استخدم الأسهم للتحريك`, `Corner ${i + 1}, use the arrow keys to move`)}
                onPointerDown={onDotDown(i)}
                onKeyDown={onDotKey(i)}
              />
            ))}
          </div>
          <div className="tryon-width">
            <label htmlFor={`${ids}-width`}>{tr('عرض المكتب', 'Desk width')}</label>
            <input
              id={`${ids}-width`}
              type="number"
              inputMode="numeric"
              min={40}
              max={400}
              value={width}
              onChange={(e) => setWidth(e.target.value)}
              aria-invalid={!widthOk}
            />
            <span>{tr('سم', 'cm')}</span>
          </div>
          {!widthOk && <p className="tryon-error">{tr('اكتب عرضًا بين 40 و400 سم.', 'Enter a width between 40 and 400 cm.')}</p>}
          {error && <p className="tryon-error" role="alert">{error}</p>}
        </div>
      )}

      {step === 'waiting' && (
        <div className="tryon-step tryon-wait" role="status">
          {preview && <img src={preview} alt="" aria-hidden="true" />}
          <div className="tryon-spinner" aria-hidden="true" />
          <p>{status?.message ?? tr('نجهّز صورتك…', 'Preparing your image…')}</p>
          <p className="tryon-note">{tr('يستغرق ذلك عادةً من نصف دقيقة إلى دقيقتين.', 'This usually takes 30 seconds to 2 minutes.')}</p>
        </div>
      )}

      {step === 'done' && status?.image && (
        <div className="tryon-step">
          <img className="tryon-result" src={status.image} alt={tr(`${product.name} على مكتبك`, `${product.name} on your desk`)} />
          <div className="tryon-actions">
            <a className="k-btn k-btn-primary" href={status.image} download={`kent-${product.slug}.jpg`}>
              <Download size={16} strokeWidth={1.5} aria-hidden="true" />
              {tr('حمّل الصورة', 'Download the image')}
            </a>
            <button type="button" className="k-btn k-btn-outline" onClick={restart}>
              {tr('جرّب صورة أخرى', 'Try another photo')}
            </button>
          </div>
        </div>
      )}

      {step === 'error' && (
        <div className="tryon-step">
          <p className="tryon-error" role="alert">{error}</p>
          <div className="tryon-actions">
            <button type="button" className="k-btn k-btn-outline" onClick={restart}>
              {tr('حاول مرة أخرى', 'Try again')}
            </button>
          </div>
        </div>
      )}
    </Modal>
  )
}
