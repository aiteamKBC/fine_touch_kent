import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { PenLine } from 'lucide-react'
import { useHomeContent } from '@/lib/homeContent'

export function HomeItems({ blockKey, children }: { blockKey: string; children: ReactNode }) {
  const { block, url } = useHomeContent()
  const items = block(blockKey)?.items
  if (!items?.length) return <>{children}</>
  return (
    <>
      {items
        .filter((i) => i.visible)
        .map((i, index) => {
          const picture = i.image && <img src={i.image} alt="" loading="lazy" />
          const link = url(i.url, '#')
          if (blockKey === 'services')
            return (
              <li key={i.id}>
                <Link to={link}>
                  <PenLine size={30} />
                  {i.title}
                </Link>
              </li>
            )
          if (blockKey === 'categories')
            return (
              <li key={i.id}>
                <Link to={link}>
                  {picture}
                  <span>{i.title}</span>
                </Link>
              </li>
            )
          if (blockKey === 'promos')
            return (
              <article key={i.id} className={`kh-promo ${index === 0 ? 'kh-new' : 'kh-corporate'}`}>
                <div>
                  <h2>{i.title}</h2>
                  <p>{i.body}</p>
                  <Link className="kh-text-link" to={link}>
                    {block(blockKey)?.button_text || i.title} ←
                  </Link>
                </div>
                {index === 0 && i.image ? (
                  <span className="kh-new-media">{picture}</span>
                ) : (
                  picture
                )}
              </article>
            )
          return (
            <article key={i.id}>
              {picture}
              <h3>{i.title}</h3>
              <p>{i.body}</p>
            </article>
          )
        })}
    </>
  )
}
