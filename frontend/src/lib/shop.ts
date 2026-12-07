import type { CartLine } from '@/stores/cart'
import type { Lang } from './i18n-config'
import type { CollectionRef, ImagePayload, ProductTile } from './types'

/** Each page is in one language only (client decision 2026-12-07). */
const OTHER_SCRIPT: Record<Lang, RegExp> = { ar: /[A-Za-z]/, en: /[؀-ۿ]/ }

/** True when `text` has no letters of the other language, so it can show on a `lang` page. */
export function fitsLang(text: string, lang: Lang): boolean {
  return !OTHER_SCRIPT[lang].test(text)
}

/** A collection's name for the page: Arabic on Arabic pages, the Latin name on English ones. */
export function collectionTitle(collection: CollectionRef, lang: Lang): string {
  return lang === 'en' ? collection.latin_name || collection.name : collection.name
}

/** The set's studio photo when the admin has one, else its catalog photo. */
export function setImage(product: ProductTile): ImagePayload | null {
  return product.card_image ?? product.image ?? null
}

/**
 * A set's short title (“Leyenda” / «ليندا»): the admin's card title when it is written in the
 * page's language (it has one value for both), otherwise the collection's name.
 */
export function setTitle(product: ProductTile, lang: Lang): string {
  if (product.card_title && fitsLang(product.card_title, lang)) return product.card_title
  return collectionTitle(product.collection, lang)
}

/** A cart line for a product in its default (or given) finish. */
export function cartLineFor(
  product: ProductTile,
  finishSlug?: string | null,
): Omit<CartLine, 'key' | 'qty'> | null {
  if (!product.is_purchasable || product.price === null) return null
  const slug = finishSlug ?? product.default_finish ?? product.finishes[0]?.slug
  const finish = product.finishes.find((f) => f.slug === slug)
  const image = setImage(product)
  return {
    slug: product.slug,
    name: product.name,
    collection: product.collection.name,
    finish: finish ? { slug: finish.slug, name: finish.name, hex: finish.swatch_hex } : null,
    image: image?.renditions.thumb ?? image?.src ?? null,
    unitPrice: product.price,
  }
}
