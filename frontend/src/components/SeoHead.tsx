import { useQuery } from '@tanstack/react-query'
import { Helmet } from 'react-helmet-async'
import { useLocation } from 'react-router-dom'
import { apiGet } from '@/lib/api'

type Metadata = {
  title: string
  description: string
  canonical: string
  lang: 'ar' | 'en'
  image: string
  robots: string
  alternates: Partial<Record<'ar' | 'en', string>>
  schema: Record<string, unknown>[]
}

/** Uses the same resolver as initial server HTML, including admin SEO overrides. */
export function SeoHead() {
  const { pathname, search } = useLocation()
  const path = pathname + search
  const { data } = useQuery({
    queryKey: ['seo', path],
    queryFn: () => apiGet<Metadata>(`seo/?path=${encodeURIComponent(path)}`),
    staleTime: 30_000,
  })
  if (!data) return null
  const json = JSON.stringify(data.schema).replace(/</g, '\\u003c')
  return (
    <Helmet>
      <title>{data.title}</title>
      <meta name="description" content={data.description} />
      <meta name="robots" content={data.robots} />
      <link rel="canonical" href={data.canonical} />
      {Object.entries(data.alternates).map(([code, href]) => (
        <link key={code} rel="alternate" hrefLang={code} href={href} />
      ))}
      {data.alternates.ar && (
        <link rel="alternate" hrefLang="x-default" href={data.alternates.ar} />
      )}
      <meta property="og:type" content="website" />
      <meta
        property="og:site_name"
        content={data.lang === 'ar' ? 'كنت فاين تاتش' : 'Kent Fine Touch'}
      />
      <meta property="og:title" content={data.title} />
      <meta property="og:description" content={data.description} />
      <meta property="og:url" content={data.canonical} />
      <meta property="og:locale" content={data.lang === 'ar' ? 'ar_EG' : 'en_US'} />
      <meta property="og:locale:alternate" content={data.lang === 'ar' ? 'en_US' : 'ar_EG'} />
      <meta name="twitter:card" content={data.image ? 'summary_large_image' : 'summary'} />
      <meta name="twitter:title" content={data.title} />
      <meta name="twitter:description" content={data.description} />
      {data.image && <meta property="og:image" content={data.image} />}
      {data.image && <meta name="twitter:image" content={data.image} />}
      <script type="application/ld+json">{json}</script>
    </Helmet>
  )
}
