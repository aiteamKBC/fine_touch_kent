// <model-viewer> (@google/model-viewer) as a JSX element. The library is imported on demand in
// components/product/ModelViewer3D.tsx; these are the attributes the site uses.
import type { DetailedHTMLProps, HTMLAttributes } from 'react'

type ModelViewerAttributes = DetailedHTMLProps<HTMLAttributes<HTMLElement>, HTMLElement> & {
  src?: string
  poster?: string
  alt?: string
  loading?: 'auto' | 'lazy' | 'eager'
  reveal?: 'auto' | 'manual'
  ar?: boolean | ''
  'ar-modes'?: string
  'ar-scale'?: 'auto' | 'fixed'
  'ar-placement'?: 'floor' | 'wall'
  'camera-controls'?: boolean | ''
  'touch-action'?: 'pan-y' | 'pan-x' | 'none'
  'auto-rotate'?: boolean | ''
  'auto-rotate-delay'?: number | string
  'rotation-per-second'?: string
  'interaction-prompt'?: 'auto' | 'none'
  'shadow-intensity'?: number | string
  'shadow-softness'?: number | string
  'environment-image'?: string
  exposure?: number | string
  'camera-orbit'?: string
  'min-camera-orbit'?: string
  'max-camera-orbit'?: string
}

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'model-viewer': ModelViewerAttributes
    }
  }
}
