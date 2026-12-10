import { Box, Maximize2, Minimize2, Rotate3d } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import type { Finish, ProductHotspot, ProductImage } from '@/lib/types'
import { useLang } from '@/lib/useLang'
import '@/styles/viewer3d.css'

/** What model-viewer exposes that this component uses (the library ships no React types). */
type ModelViewerElement = HTMLElement & {
  model?: {
    materials: {
      name: string
      pbrMetallicRoughness: { setBaseColorFactor(color: string): void }
    }[]
  }
  canActivateAR?: boolean
}

export type Viewer3DProduct = {
  name: string
  model_3d?: string | null
  model_material?: string
  hotspots?: ProductHotspot[]
  dimensions?: string
  materials?: string
}

const reducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * The 3D showroom viewer. Nothing heavy loads until the stage nears the screen: then the
 * model-viewer library (its own chunk) and the model. Drag to turn 360°, pinch or scroll to zoom,
 * two fingers or right-drag to pan; it turns slowly until the visitor takes over. The chosen
 * finish recolours the model's finish material live; hotspots open short cards; on phones that
 * support it, "View in your room" places the piece at true size (AR). If the library or the
 * model fails, `onFail` is called so the page can show the photos instead.
 * Give it a `key` per model so a new model starts over (loading bar, slow turn, no open card).
 */
export function ModelViewer3D({
  product,
  finish,
  poster,
  onFail,
}: {
  product: Viewer3DProduct
  finish: Finish | null
  poster?: ProductImage | null
  onFail: () => void
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const stageRef = useRef<HTMLDivElement>(null)
  const viewerRef = useRef<ModelViewerElement | null>(null)
  const [near, setNear] = useState(false)
  const [ready, setReady] = useState(false)
  const [progress, setProgress] = useState(0)
  const [loaded, setLoaded] = useState(false)
  const [spinning, setSpinning] = useState(!reducedMotion())
  const [open, setOpen] = useState<number | null>(null)
  const [full, setFull] = useState<'none' | 'native' | 'window'>('none')
  const failRef = useRef(onFail)
  useEffect(() => {
    failRef.current = onFail
  })

  // Lazy loading, step 1: wait until the stage is near the screen.
  useEffect(() => {
    const el = stageRef.current
    if (!el) return
    const seen = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting)) {
          setNear(true)
          seen.disconnect()
        }
      },
      { rootMargin: '200px 0px' },
    )
    seen.observe(el)
    return () => seen.disconnect()
  }, [])

  // Step 2: only then fetch the library (code-split by Vite).
  useEffect(() => {
    if (!near) return
    let alive = true
    import('@google/model-viewer')
      .then(() => alive && setReady(true))
      .catch(() => alive && failRef.current())
    return () => {
      alive = false
    }
  }, [near])

  // model-viewer's events are DOM events; React 18 does not bind them from props.
  const attach = useCallback((node: HTMLElement | null) => {
    viewerRef.current = node as ModelViewerElement | null
  }, [])
  useEffect(() => {
    const mv = viewerRef.current
    if (!mv || !ready) return
    const onProgress = (e: Event) => setProgress((e as CustomEvent<{ totalProgress: number }>).detail.totalProgress)
    const onLoad = () => setLoaded(true)
    const onError = () => failRef.current()
    const onCamera = (e: Event) => {
      if ((e as CustomEvent<{ source: string }>).detail.source === 'user-interaction') setSpinning(false)
    }
    mv.addEventListener('progress', onProgress)
    mv.addEventListener('load', onLoad)
    mv.addEventListener('error', onError)
    mv.addEventListener('camera-change', onCamera)
    return () => {
      mv.removeEventListener('progress', onProgress)
      mv.removeEventListener('load', onLoad)
      mv.removeEventListener('error', onError)
      mv.removeEventListener('camera-change', onCamera)
    }
  }, [ready])

  // Live finish: the finish's swatch colour on the model's finish material.
  useEffect(() => {
    const name = product.model_material
    if (!loaded || !finish || !name) return
    const material = viewerRef.current?.model?.materials.find((m) => m.name === name)
    material?.pbrMetallicRoughness.setBaseColorFactor(finish.swatch_hex)
  }, [loaded, finish, product.model_material])

  // Fullscreen: the real API where allowed, otherwise the stage covers the window.
  const toggleFull = async () => {
    if (document.fullscreenElement) {
      await document.exitFullscreen().catch(() => {})
      return
    }
    if (full === 'window') {
      setFull('none')
      return
    }
    try {
      if (!stageRef.current?.requestFullscreen) throw new Error('unsupported')
      await stageRef.current.requestFullscreen()
    } catch {
      setFull('window')
    }
  }
  useEffect(() => {
    const onChange = () => setFull(document.fullscreenElement ? 'native' : 'none')
    document.addEventListener('fullscreenchange', onChange)
    return () => document.removeEventListener('fullscreenchange', onChange)
  }, [])
  useEffect(() => {
    if (full !== 'window') return
    const html = document.documentElement
    const before = html.style.overflow
    html.style.overflow = 'hidden'
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setFull('none')
    window.addEventListener('keydown', onKey)
    return () => {
      html.style.overflow = before
      window.removeEventListener('keydown', onKey)
    }
  }, [full])
  useEffect(() => {
    if (open === null) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(null)
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open])

  const cardText = (h: ProductHotspot) => {
    if (h.kind === 'finish')
      return [finish?.name, product.materials?.split('\n')[0]].filter(Boolean).join(' · ')
    if (h.kind === 'dimensions') return product.dimensions || ''
    return h.text
  }

  const pct = Math.round(progress * 100)
  const isFull = full !== 'none'
  return (
    <div
      ref={stageRef}
      className={`v3d${full === 'window' ? ' is-window' : ''}${loaded ? ' is-loaded' : ''}`}
      onClick={(e) => {
        if (!(e.target as HTMLElement).closest('.v3d-hs')) setOpen(null)
      }}
    >
      {!loaded && poster && (
        <img className="v3d-poster" src={poster.renditions.large ?? poster.src} alt="" aria-hidden="true" />
      )}

      {ready && product.model_3d && (
        <model-viewer
          ref={attach}
          src={product.model_3d}
          alt={tr(`نموذج ثلاثي الأبعاد: ${product.name}`, `3D model: ${product.name}`)}
          loading="eager"
          camera-controls=""
          touch-action={isFull ? 'none' : 'pan-y'}
          auto-rotate={spinning ? '' : undefined}
          auto-rotate-delay="0"
          rotation-per-second="12deg"
          interaction-prompt="none"
          shadow-intensity="1"
          shadow-softness="1"
          environment-image="neutral"
          exposure="1.05"
          camera-orbit="35deg 72deg auto"
          min-camera-orbit="auto 10deg auto"
          max-camera-orbit="auto 95deg auto"
          ar=""
          ar-modes="webxr scene-viewer quick-look"
          ar-scale="fixed"
          ar-placement="floor"
        >
          {(product.hotspots ?? []).map((h) => (
            <button
              key={h.id}
              type="button"
              slot={`hotspot-${h.id}`}
              data-position={h.position}
              data-normal={h.normal || undefined}
              className="v3d-hs"
              aria-expanded={open === h.id}
              aria-label={h.title}
              onClick={() => {
                setOpen(open === h.id ? null : h.id)
                setSpinning(false)
              }}
            >
              {open === h.id && (
                <span className="v3d-card" role="note">
                  <b>{h.title}</b>
                  <span className="num whitespace-pre-line">{cardText(h)}</span>
                </span>
              )}
            </button>
          ))}
          <button slot="ar-button" type="button" className="v3d-ar">
            <Box size={18} strokeWidth={1.5} aria-hidden="true" />
            {tr('شاهدها في غرفتك', 'View in your room')}
          </button>
          <div slot="progress-bar" />
        </model-viewer>
      )}

      {!loaded && (
        <div className="v3d-progress" role="status">
          <div>
            <i style={{ width: `${ready ? pct : 0}%` }} />
          </div>
          <span>
            {!near
              ? tr('يُحمَّل العرض ثلاثي الأبعاد عند ظهوره', '3D view loads when it comes into view')
              : !ready
                ? tr('جارٍ تحضير العرض ثلاثي الأبعاد…', 'Preparing the 3D view…')
                : tr(`جارٍ تحميل النموذج ${pct}%`, `Loading the model ${pct}%`)}
          </span>
        </div>
      )}

      <div className="v3d-tools">
        <button type="button" className="v3d-tool" onClick={toggleFull}>
          {isFull ? (
            <Minimize2 size={16} strokeWidth={1.6} aria-hidden="true" />
          ) : (
            <Maximize2 size={16} strokeWidth={1.6} aria-hidden="true" />
          )}
          {isFull ? tr('إغلاق ملء الشاشة', 'Exit full screen') : tr('ملء الشاشة', 'Full screen')}
        </button>
      </div>

      {loaded && spinning && (
        <p className="v3d-hint">
          <Rotate3d size={16} strokeWidth={1.5} aria-hidden="true" />
          {tr('اسحب للتدوير · قرّب للتكبير', 'Drag to turn · pinch or scroll to zoom')}
        </p>
      )}
    </div>
  )
}
