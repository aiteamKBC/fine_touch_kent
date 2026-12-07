/**
 * Nameplate preview geometry and the PNG snapshot (spec §9.5). The photo
 * (brand/reference-mockups/9.png, engraving painted out by scripts/crop_reference_images.py)
 * has an empty leather panel; the text is engraved over it.
 */
// Engraving typefaces only (the customer's choice); the site's own fonts load in index.css.
import '@fontsource/amiri/400.css'
import '@fontsource/amiri/700.css'
import '@fontsource/amiri/400-italic.css'
import '@fontsource/cormorant-garamond/500.css'
import '@fontsource/cormorant-garamond/500-italic.css'
import '@fontsource/noto-naskh-arabic/700.css'
import '@fontsource/noto-naskh-arabic/400.css'
import '@fontsource/aref-ruqaa/700.css'
import '@fontsource/aref-ruqaa/400.css'
import '@fontsource/noto-nastaliq-urdu/700.css'
import '@fontsource/noto-nastaliq-urdu/400.css'
import '@fontsource/noto-kufi-arabic/600.css'
import '@fontsource/noto-kufi-arabic/400.css'
import '@fontsource/cairo/600.css'
import '@fontsource/cairo/400.css'
import '@fontsource/libre-baskerville/400.css'
import '@fontsource/libre-baskerville/700.css'
import '@fontsource/lora/500.css'

export const NAMEPLATE_PHOTO = { src: '/images/ref/nameplate-photo.webp', width: 796, height: 587 }

// The leather panel in the photo, as fractions of the image (left, top, right, bottom).
export const PANEL = { left: 0.262, top: 0.385, right: 0.738, bottom: 0.565 }
export const TILT_DEG = -0.8

/**
 * Engraving lettering (all self-hosted, SIL OFL): the Arabic scripts, then the Latin
 * typefaces for a name written in English. `font` is the typeface's own name, shown in the
 * picker. `scale` evens out each script's visual size so every name fits the plate the same
 * way (`titleScale` for the smaller title line), `leading` leaves room for tall strokes,
 * `family` sets Arabic text and `latin` sets Latin text. `hidden` keeps an older choice
 * readable on past requests without offering it in the picker.
 */
export const ENGRAVING_FONTS = [
  {
    id: 'naskh',
    group: 'ar',
    ar: 'نسخ كلاسيكي',
    en: 'Classic Naskh',
    font: 'Noto Naskh Arabic',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 0.9,
  },
  {
    id: 'classic',
    group: 'ar',
    ar: 'أميري',
    en: 'Amiri',
    font: 'Amiri',
    family: "'Amiri', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 1,
  },
  {
    id: 'ruqaa',
    group: 'ar',
    ar: 'رقعة',
    en: 'Ruqaa',
    font: 'Aref Ruqaa',
    family: "'Aref Ruqaa', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 1,
  },
  {
    id: 'kufi',
    group: 'ar',
    ar: 'كوفي',
    en: 'Kufi',
    font: 'Noto Kufi Arabic',
    family: "'Noto Kufi Arabic', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.8,
    leading: 1.6,
  },
  {
    id: 'modern',
    group: 'ar',
    ar: 'عصري',
    en: 'Modern',
    font: 'Cairo',
    family: "'Cairo', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.92,
  },
  {
    id: 'nastaliq',
    group: 'ar',
    hidden: true,
    ar: 'فارسي',
    en: 'Farsi (Nastaliq)',
    font: 'Noto Nastaliq Urdu',
    family: "'Noto Nastaliq Urdu', serif",
    latin: "'Cormorant Garamond', serif",
    weight: 700,
    scale: 0.72,
    titleScale: 0.95,
    leading: 2.1,
  },
  {
    id: 'lora',
    group: 'en',
    ar: 'Lora',
    en: 'Lora',
    font: 'Lora',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Lora', serif",
    weight: 700,
    scale: 0.9,
  },
  {
    id: 'baskerville',
    group: 'en',
    ar: 'Libre Baskerville',
    en: 'Libre Baskerville',
    font: 'Libre Baskerville',
    family: "'Noto Naskh Arabic', serif",
    latin: "'Libre Baskerville', serif",
    weight: 700,
    scale: 0.9,
  },
  {
    id: 'inter',
    group: 'en',
    ar: 'Inter',
    en: 'Inter',
    font: 'Inter',
    family: "'Cairo', sans-serif",
    latin: "'Inter', sans-serif",
    weight: 600,
    scale: 0.92,
  },
] as const

export type EngravingStyle = (typeof ENGRAVING_FONTS)[number]['id']

export type EngravingFont = (typeof ENGRAVING_FONTS)[number] & {
  titleScale?: number
  leading?: number
  hidden?: boolean
}

/** The lettering a new nameplate starts with. */
export const DEFAULT_ENGRAVING: EngravingStyle = 'naskh'

export const engravingFont = (style: string): EngravingFont =>
  ENGRAVING_FONTS.find((f) => f.id === style) ?? ENGRAVING_FONTS[0]

export const isArabic = (text: string) => /[؀-ۿ]/.test(text)

/** Family, weight and size factor for a line; a title line is set one weight lighter. */
export function fontFor(style: EngravingStyle, text: string, weight?: number) {
  const font = engravingFont(style)
  const arabic = isArabic(text)
  const title = weight !== undefined
  return {
    family: arabic ? font.family : font.latin,
    weight: weight ?? (arabic ? font.weight : 500),
    scale: arabic ? ((title ? font.titleScale : undefined) ?? font.scale) : 1,
    leading: arabic ? (font.leading ?? 1.35) : 1.35,
  }
}

/** Shrink long lines so they always fit the panel (auto-fit, spec §9.5). */
export function fitSize(text: string, base: number, maxChars: number) {
  const n = Math.max(1, [...text].length)
  return n <= maxChars ? base : (base * maxChars) / n
}

/**
 * The preview as a PNG file, attached to the personalization request (spec §9.5).
 * Drawn on a canvas from the same photo and text, so it matches what the visitor saw.
 */
export async function nameplateSnapshot(
  name: string,
  title: string,
  style: EngravingStyle,
): Promise<File | null> {
  try {
    await document.fonts.ready
    const img = new Image()
    img.src = NAMEPLATE_PHOTO.src
    await img.decode()
    const scale = 2
    const w = NAMEPLATE_PHOTO.width * scale
    const h = NAMEPLATE_PHOTO.height * scale
    const canvas = document.createElement('canvas')
    canvas.width = w
    canvas.height = h
    const ctx = canvas.getContext('2d')
    if (!ctx) return null
    ctx.drawImage(img, 0, 0, w, h)
    const panel = {
      x: PANEL.left * w,
      y: PANEL.top * h,
      w: (PANEL.right - PANEL.left) * w,
      h: (PANEL.bottom - PANEL.top) * h,
    }
    ctx.save()
    ctx.translate(panel.x + panel.w / 2, panel.y + panel.h / 2)
    ctx.rotate((TILT_DEG * Math.PI) / 180)
    const gold = ctx.createLinearGradient(0, -panel.h / 2, 0, panel.h / 2)
    gold.addColorStop(0, '#f0d9a6')
    gold.addColorStop(0.5, '#d2ad6a')
    gold.addColorStop(1, '#a67f3e')
    const draw = (text: string, sizeCqw: number, y: number, weight: number, family: string) => {
      ctx.font = `${weight} ${(sizeCqw / 100) * w}px ${family}`
      ctx.direction = isArabic(text) ? 'rtl' : 'ltr'
      ctx.textAlign = 'center'
      ctx.textBaseline = 'middle'
      ctx.fillStyle = 'rgba(0,0,0,.55)'
      ctx.fillText(text, 0, y + scale)
      ctx.fillStyle = gold
      ctx.fillText(text, 0, y)
    }
    const nameFont = fontFor(style, name)
    const titleFont = fontFor(style, title, 400)
    // Make sure the chosen script is downloaded before drawing with it.
    await Promise.all([
      document.fonts.load(`${nameFont.weight} 40px ${nameFont.family}`, name),
      title ? document.fonts.load(`${titleFont.weight} 40px ${titleFont.family}`, title) : null,
    ])
    const offset = title ? panel.h * 0.16 : 0
    draw(name, fitSize(name, 5.4, 14) * nameFont.scale, -offset, nameFont.weight, nameFont.family)
    if (title)
      draw(
        title,
        fitSize(title, 2.9, 24) * titleFont.scale,
        panel.h * 0.27,
        titleFont.weight,
        titleFont.family,
      )
    ctx.restore()
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/png'))
    return blob ? new File([blob], 'nameplate-preview.png', { type: 'image/png' }) : null
  } catch {
    return null
  }
}

/** A cart line's design in one short line: name · title · lettering (page language). */
export function designSummary(
  design: { line1?: string; line2?: string; style?: string },
  lang: 'ar' | 'en',
): string {
  const lettering = design.style ? engravingFont(design.style)[lang] : ''
  return [design.line1, design.line2, lettering].filter(Boolean).join(' · ')
}
