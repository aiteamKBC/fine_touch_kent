import { BackButton } from '@/components/layout/BackButton'
import { Link } from 'react-router-dom'
import { ButtonLink } from '@/components/ui/Button'
import { ErrorState } from '@/components/ui/States'
import { useCollections } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'

export default function CollectionIndexPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data, isPending, isError, refetch } = useCollections()
  const ordered = [...(data ?? [])].sort((a, b) => Number(b.is_featured) - Number(a.is_featured))
  return (
    <div className="collection-index container-k">
      <BackButton />
      <nav className="page-crumb">
        <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link> / {tr('المجموعات', 'Collections')}
      </nav>
      <div className="catalog-heading">
        <h1>{tr('مجموعات صُممت لتليق بمكتبكم', 'Collections made for your desk')}</h1>
        <p>
          {tr(
            'مجموعات متكاملة من إكسسوارات المكتب التنفيذية، تجمع بين جمال الخشب وأناقة الجلد وتفاصيل مختارة بعناية.',
            'Complete executive desk collections, bringing together the character of wood, elegant leather and considered details.',
          )}
        </p>
      </div>
      {isError && <ErrorState onRetry={() => refetch()} />}
      <div className="collection-cards" aria-busy={isPending}>
        {ordered.map((collection, index) => (
          <article
            key={collection.slug}
            className={index === 0 ? 'collection-cover featured' : 'collection-cover'}
          >
            <Link
              to={lp(lang, `/collections/${collection.slug}`)}
              className="collection-cover-image"
              tabIndex={-1}
              aria-hidden="true"
            >
              {collection.cover_image && (
                <img
                  src={collection.cover_image.renditions.large ?? collection.cover_image.src}
                  alt=""
                  loading={index === 0 ? 'eager' : 'lazy'}
                />
              )}
            </Link>
            <div className="collection-cover-copy">
              <span className="editorial-kicker">
                {lang === 'ar' ? collection.name : collection.slug.toUpperCase()}
                <span />
              </span>
              <h2>{collection.name}</h2>
              <p>{collection.descriptor}</p>
              <ButtonLink to={lp(lang, `/collections/${collection.slug}`)}>
                {tr('اكتشف المجموعة', 'Discover the collection')}{' '}
                <span aria-hidden="true">{lang === 'ar' ? '←' : '→'}</span>
              </ButtonLink>
            </div>
          </article>
        ))}
      </div>
      <section className="olive-callout">
        <div>
          <h2>{tr('مشاريع مخصصة لهويتكم', 'Made for your identity')}</h2>
          <p>
            {tr(
              'تصاميم وتنسيقات خاصة لمكاتبكم، بما يتناسب مع هوية مؤسستكم.',
              'Tailored desk collections that reflect the identity of your organization.',
            )}
          </p>
        </div>
        <ButtonLink to={lp(lang, '/corporate')}>
          {tr('اطلب مشروعًا مخصصًا', 'Discuss your project')}
        </ButtonLink>
      </section>
    </div>
  )
}
