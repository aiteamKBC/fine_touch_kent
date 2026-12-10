import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { apiGet } from './api'
import type { Lang } from './i18n-config'
import type {
  CataloguePayload,
  CollectionDetail,
  CollectionSummary,
  Finish,
  Paginated,
  ProductDetail,
  ProductTile,
  ProductType,
  SettingsPayload,
} from './types'
import { useLang } from './useLang'

const hour = 60 * 60 * 1000

export function useSettings() {
  const lang = useLang()
  return useQuery({
    queryKey: ['settings', lang],
    queryFn: () => apiGet<SettingsPayload>('settings/', lang, { cache: 'no-cache' }),
    staleTime: 30_000,
    refetchOnWindowFocus: 'always',
  })
}

export function useCatalogue() {
  const lang = useLang()
  return useQuery({
    queryKey: ['catalogue', lang],
    queryFn: () => apiGet<CataloguePayload>('catalogue/', lang, { cache: 'no-cache' }),
    staleTime: 30_000,
  })
}

export function useCollections() {
  const lang = useLang()
  return useQuery({
    queryKey: ['collections', lang],
    queryFn: () => apiGet<CollectionSummary[]>('collections/', lang),
  })
}

export function useCollection(slug: string | undefined) {
  const lang = useLang()
  return useQuery({
    queryKey: ['collection', slug, lang],
    queryFn: () => apiGet<CollectionDetail>(`collections/${slug}/`, lang),
    enabled: Boolean(slug),
  })
}

export function useProductTypes() {
  const lang = useLang()
  return useQuery({
    queryKey: ['product-types', lang],
    queryFn: () => apiGet<ProductType[]>('product-types/', lang),
    staleTime: hour,
  })
}

export function useFinishes() {
  const lang = useLang()
  return useQuery({
    queryKey: ['finishes', lang],
    queryFn: () => apiGet<Finish[]>('finishes/', lang),
    staleTime: hour,
  })
}

export type ProductFilters = {
  q?: string
  finish?: string
  personalizable?: boolean
  sort?: string
  type?: string
  collection?: string
  featured?: boolean
  /** Only products with a 3D model (3D showroom). */
  has3d?: boolean
  page?: number
  pageSize?: number
}

export function productsPath(f: ProductFilters): string {
  const params = new URLSearchParams()
  if (f.type) params.set('type', f.type)
  if (f.collection) params.set('collection', f.collection)
  if (f.q) params.set('q', f.q)
  if (f.finish) params.set('finish', f.finish)
  if (f.personalizable) params.set('personalizable', '1')
  if (f.sort) params.set('sort', f.sort)
  if (f.featured) params.set('featured', '1')
  if (f.has3d) params.set('has_3d', '1')
  if (f.page && f.page > 1) params.set('page', String(f.page))
  if (f.pageSize) params.set('page_size', String(f.pageSize))
  const qs = params.toString()
  return `products/${qs ? `?${qs}` : ''}`
}

export function useProducts(filters: ProductFilters) {
  const lang = useLang()
  return useQuery({
    queryKey: ['products', filters, lang],
    queryFn: () =>
      apiGet<Paginated<ProductTile>>(productsPath(filters), lang, { cache: 'no-cache' }),
    refetchOnWindowFocus: 'always',
    placeholderData: keepPreviousData,
  })
}

export function useProduct(slug: string | undefined) {
  const lang = useLang()
  return useQuery({
    queryKey: ['product', slug, lang],
    queryFn: () => apiGet<ProductDetail>(`products/${slug}/`, lang, { cache: 'no-cache' }),
    enabled: Boolean(slug),
  })
}

export type { Lang }
