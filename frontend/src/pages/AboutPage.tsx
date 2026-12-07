import { BackButton } from '@/components/layout/BackButton'
import { Diamond, Layers, SlidersHorizontal } from 'lucide-react'
import { Button, ButtonLink } from '@/components/ui/Button'
import { useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'

export default function AboutPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data: settings } = useSettings()
  const openQuote = useQuote((state) => state.openQuote)
  const slots = settings?.media_slots
  // Lifestyle photos: media slots once uploaded, else stand-ins cut from the approved design.
  const ref = (name: string) => `/images/ref/${name}.webp`
  const workshop = slots?.ABOUT_WORKSHOP?.src ?? ref('about-hero')
  const sections = [
    {
      title: tr('اختيار الأخشاب', 'The character of wood'),
      body: tr(
        'درجات خشبية دافئة وعروق تمنح كل قطعة طابعًا مميزًا، في تنسيق متوازن مع تفاصيل المكتب.',
        'Warm wood tones and distinctive grain give every piece its character, in harmony with your desk.',
      ),
      image: slots?.CRAFT_WOOD?.src ?? ref('craft-wood'),
    },
    {
      title: tr('تشطيب الجلد', 'Leather details'),
      body: tr(
        'ملمس أنيق وتفاصيل تشطيب مدروسة تمنح مساحة العمل حضورًا هادئًا واستخدامًا مريحًا.',
        'Elegant texture and considered finishing bring a composed presence and comfort to your workspace.',
      ),
      image: slots?.CRAFT_LEATHER?.src ?? ref('craft-leather'),
    },
    {
      title: tr('لوحات الأسماء المنقوشة', 'A personal signature'),
      body: tr(
        'خصّصوا لوحة الاسم بالنص والشعار المناسبين لهويتكم، مع مراجعة التصميم واعتماده قبل التنفيذ.',
        'Personalize a nameplate with your name and emblem, with artwork reviewed and approved before production.',
      ),
      image: ref('craft-nameplate'),
    },
  ]
  return (
    <div className="about-page container-k">
      <BackButton />
      <section className="about-hero">
        <div>
          <p className="editorial-kicker">
            <span />
            {tr('عن كنت', 'ABOUT KENT')}
          </p>
          <h1>{tr('تفاصيل تصنع حضورًا', 'Details that make a presence')}</h1>
          <p>
            {tr(
              'كنت علامة متخصصة في إكسسوارات المكاتب التنفيذية الخشبية والجلدية. نجمع جمال الخامات وتناسق التفاصيل لنقدم مساحة عمل أنيقة ومنظمة تعكس ذوقًا شخصيًا راقيًا.',
              'Kent specializes in wood and leather accessories for executive desks. Considered materials and balanced details create an elegant, organized workspace with a personal character.',
            )}
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <ButtonLink to={lp(lang, '/corporate')}>
              {tr('استفسار مؤسسي', 'Corporate enquiry')}
            </ButtonLink>
            <ButtonLink variant="secondary" to={lp(lang, '/personalization')}>
              {tr('خدمات التخصيص', 'Personalization')}
            </ButtonLink>
          </div>
        </div>
        <div className="about-photo">
          <img
            src={workshop}
            alt={tr('تفاصيل صينية من الخشب والجلد', 'Wood and leather tray detail')}
          />
        </div>
      </section>
      <div className="craft-stories">
        {sections.map((section, index) => (
          <section className={`craft-story craft-story-${index}`} key={section.title}>
            <div>
              <h2>{section.title}</h2>
              <p>{section.body}</p>
            </div>
            <div className="about-photo">
              <img src={section.image} alt={section.title} loading="lazy" />
            </div>
          </section>
        ))}
      </div>
      <section className="values-strip">
        <h2>{tr('قيمنا', 'Our values')}</h2>
        {[
          {
            Icon: Diamond,
            title: tr('جودة مدروسة', 'Considered quality'),
            body: tr('في الخامات والتنفيذ والتفاصيل.', 'In materials, finishing and details.'),
          },
          {
            Icon: Layers,
            title: tr('تصميم متوازن', 'Balanced design'),
            body: tr('يجمع بين العملية والأناقة.', 'Practicality alongside elegance.'),
          },
          {
            Icon: SlidersHorizontal,
            title: tr('تخصيص مرن', 'A personal approach'),
            body: tr(
              'يلائم احتياجات العمل وأسلوبك الخاص.',
              'For your working needs and personal style.',
            ),
          },
        ].map(({ Icon, title, body }) => (
          <div key={title}>
            <Icon size={29} strokeWidth={1.2} />
            <h3>{title}</h3>
            <p>{body}</p>
          </div>
        ))}
      </section>
      <div className="about-nameplate">
        <img
          src={ref('nameplate-banner')}
          alt={tr('لوحة اسم من كنت', 'A Kent nameplate')}
          loading="lazy"
        />
      </div>
      <section className="olive-callout">
        <div>
          <h2>{tr('استفسار مؤسسي أو للتخصيص', 'For your organization, or just for you')}</h2>
          <p>
            {tr(
              'نساعدك في اختيار القطع المناسبة لمكتبك مع خيارات التخصيص.',
              'We can help you select the right pieces and personalization for your desk.',
            )}
          </p>
        </div>
        <Button onClick={() => openQuote({ source: 'about' })}>
          {tr('تواصل معنا', 'Contact us')}
        </Button>
      </section>
    </div>
  )
}
