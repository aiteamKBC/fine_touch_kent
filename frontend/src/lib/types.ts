// Mirrors the Django serializers (backend/apps/*/serializers.py).

export type ImagePayload = {
  src: string
  original: string
  renditions: Partial<Record<'thumb' | 'card' | 'large' | 'zoom', string>>
  srcset: string
  alt: string
}

export type ProductImage = ImagePayload & {
  id: number
  finish: string | null
  is_primary: boolean
}

export type Finish = {
  slug: string
  name: string
  swatch_hex: string
  swatch_image: string | null
}

export type ProductType = {
  slug: string
  name: string
  /** A piece of this type to illustrate it; null until one has a photo. */
  image?: ProductImage | null
}
export type CollectionRef = { slug: string; name: string; latin_name: string }

export type ProductTile = {
  slug: string
  name: string
  /** Short card line under the collection name, e.g. “14-piece set”; may be empty. */
  subtitle: string
  /** Title and studio photo for set cards, set in the admin; empty/null = use the defaults. */
  card_title?: string
  card_image?: ImagePayload | null
  /** False when stock is tracked and none is left. */
  in_stock?: boolean
  /** Units left when stock is tracked; null = made to order. */
  stock_left?: number | null
  collection: CollectionRef
  product_type: string
  finishes: Finish[]
  default_finish: string | null
  price: number | null
  currency: 'EGP' | null
  is_purchasable: boolean
  is_personalizable: boolean
  is_full_set: boolean
  piece_count: number | null
  image: ProductImage | null
  hover_image: ProductImage | null
  /** The product has a 3D model (3D showroom, badge). */
  has_3d?: boolean
}

/** A tappable point on a 3D model (Admin → piece/set → 3D hotspots). */
export type ProductHotspot = {
  id: number
  /** finish: shows the chosen finish; dimensions: the product's dimensions; note: its text. */
  kind: 'finish' | 'dimensions' | 'note'
  title: string
  text: string
  /** "x y z" in the model's metres. */
  position: string
  normal: string
}

export type Seo = { title: string; description: string }

export type SetComponent = {
  finishes?: Finish[]
  slug: string
  name: string
  product_type: string
  quantity: number
  finish: Finish | null
  dimensions: string
  price: number | null
  is_purchasable: boolean
  in_stock: boolean
  /** False when the piece is hidden on the site (no link to it). */
  is_available: boolean
  image: ProductImage | null
}

export type ProductDetail = ProductTile & {
  short_description: string
  description: string
  materials: string
  dimensions: string
  care: string
  images: ProductImage[]
  images_by_finish: Record<string, ProductImage[]>
  /** The pieces of a full set; empty for a single piece. */
  components: SetComponent[]
  /** .glb for the 3D viewer; null = photos only. */
  model_3d?: string | null
  /** Material in the model recoloured with the chosen finish; empty = keep the model's colours. */
  model_material?: string
  hotspots?: ProductHotspot[]
  related: ProductTile[]
  seo: Seo
}

export type Paginated<T> = {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export type CollectionSummary = {
  slug: string
  name: string
  latin_name: string
  descriptor: string
  is_featured: boolean
  piece_count: number | null
  product_count: number
  cover_image: ImagePayload | null
  hero_image: ImagePayload | null
  preview: { slug: string; name: string; image: ProductImage | null }[]
}

export type CollectionDetail = CollectionSummary & {
  story: string
  product_types: ProductType[]
  finishes: Finish[]
  products: ProductTile[]
  full_set: ProductTile | null
  seo: Seo
}

export type SiteInfo = {
  company_name: string
  founded_year: string
  phone: string
  whatsapp: string
  public_email: string
  address: string
  hours: string
  map_embed_url: string
  social: { facebook: string; instagram: string; linkedin: string }
  free_shipping_threshold: number
  personalization_fee: number | null
  /** Customer cancellation terms (Admin → Site settings → Shipping & pricing). */
  cancellation?: { free_hours: number; fee_percent: number }
  currency: 'EGP'
  default_og_image: string | null
  analytics: { ga4_id: string; meta_pixel_id: string }
  /** try_on: "Try it on your desk" is set up on the server (Blender installed). */
  features?: { try_on: boolean }
}

/** GET /api/try-on/<id>/ */
export type TryOnStatus = {
  id: string
  status: 'queued' | 'running' | 'done' | 'failed' | 'unavailable'
  message: string
  image: string | null
}

export type MediaSlotKey =
  | 'HERO_MAIN'
  | 'HERO_MAIN_MOBILE'
  | 'COLLECTIONS_HERO'
  | 'CRAFT_WOOD'
  | 'CRAFT_LEATHER'
  | 'CRAFT_GOLD'
  | 'PERSONALIZATION_HERO'
  | 'CORPORATE_HERO'
  | 'CORPORATE_BOARDROOM'
  | 'ABOUT_WORKSHOP'
  | 'OG_DEFAULT'

export type HomeItem = {
  group?: 'main' | 'services' | 'contact' | 'legal'
  id: number
  title: string
  body: string
  image: string | null
  /** Hero slides only: MP4/WebM, the image is its poster. */
  video?: string | null
  url: string
  visible: boolean
}
export type HomeSection = {
  key: string
  visible: boolean
  order: number
  title: string
  subtitle: string
  eyebrow: string
  image: string | null
  /** Hero only: background video; `image` is its poster. */
  video?: string | null
  button_text: string
  button_url: string
  secondary_text: string
  secondary_url: string
  products: ProductTile[]
  products_selected: boolean
  items: HomeItem[]
}
/** Admin → Catalogue. Empty texts mean "use the design's wording". */
export type CatalogueSummary = {
  visible: boolean
  eyebrow: string
  title: string
  tagline: string
  description: string
  browse_label: string
  download_label: string
  highlights: string[]
  showcase_image: ImagePayload | null
  cover_image: ImagePayload | null
  /** URL of the uploaded PDF; null = no PDF, the download button stays hidden. */
  pdf: string | null
  page_count: number
}
export type CataloguePhoto = { id: number; caption: string; image: ImagePayload | null }
export type CataloguePageData = {
  id: number
  title: string
  subtitle: string
  image: ImagePayload | null
  /** Slug of the linked set when it is published, else null. */
  product: string | null
  photos: CataloguePhoto[]
}
export type CataloguePayload = CatalogueSummary & { pages: CataloguePageData[] }

export type SettingsPayload = {
  catalogue?: CatalogueSummary
  home?: {
    sections?: HomeSection[]
    title: string
    subtitle: string
    show_filters: boolean
    sets_per_page: number
    corporate: { show: boolean; title: string; button: string; image: string | null }
  }
  site: SiteInfo
  trust_stats: { value: string; label: string }[]
  media_slots: Partial<Record<MediaSlotKey | string, ImagePayload | null>>
}
