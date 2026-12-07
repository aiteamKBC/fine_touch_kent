import { Minus, Plus } from 'lucide-react'
import { useId, useState } from 'react'
import type { HomeItem } from '@/lib/types'
type Tr = (ar: string, en: string) => string
const FAQ = [
  {
    q: [
      'كيف أختار الطقم والمقاسات المناسبة لمكتبي؟',
      'How do I choose the right set and sizes for my desk?',
    ],
    a: [
      'ابدؤوا بمساحة سطح المكتب المتاحة ولون الخشب والجلد المحيط به، ثم قارنوا مقاسات القطع في صفحة كل طقم. ويمكنكم إرسال صورة لمكتبكم إلى «اسأل كنت» لنقترح عليكم الطقم الأنسب.',
      'Start with the free space on your desk and the wood and leather tones around it, then compare the piece sizes on each set’s page. You can also send a photo of your desk to “Ask Kent” for a suggestion.',
    ],
  },
  {
    q: [
      'هل يمكن شراء قطعة منفردة بدل الطقم الكامل؟',
      'Can I buy a single piece instead of the full set?',
    ],
    a: [
      'نعم، يمكن طلب أغلب القطع منفردة من صفحة الطقم أو من قسم «حسب القطعة».',
      'Yes. Most pieces can be ordered on their own from the set’s page or from “By piece”.',
    ],
  },
  {
    q: [
      'هل يمكن إضافة الاسم أو المسمى الوظيفي أو شعار الجهة؟',
      'Can a name, job title or organization logo be added?',
    ],
    a: [
      'نعم، ننقش الاسم والمسمى الوظيفي على لوحة الاسم، ويمكن إضافة شعار الجهة أو التوقيع حسب عرض السعر.',
      'Yes. We engrave the name and job title on the nameplate, and an organization logo or signature can be added on quotation.',
    ],
  },
  {
    q: ['كيف أطلب عرض سعر لتجهيز عدة مكاتب؟', 'How do I request a quote for several offices?'],
    a: [
      'من صفحة «طلبات الشركات والجهات» أرسلوا عدد المكاتب والقطع المطلوبة، وسيتواصل معكم فريق المبيعات بعرض سعر مفصّل.',
      'Send the number of offices and the pieces you need from the Corporate page, and our sales team will reply with a detailed quote.',
    ],
  },
] as const

export function HomeFaq({ tr, items }: { tr: Tr; items?: HomeItem[] }) {
  const [open, setOpen] = useState<number | null>(null)
  const rows = items?.length
    ? items.filter((i) => i.visible).map((i) => ({ q: [i.title, i.title], a: [i.body, i.body] }))
    : FAQ
  const base = useId()
  return (
    <ul className="faq-v2">
      {rows.map((item, i) => {
        const isOpen = open === i
        return (
          <li key={item.q[0]} className={isOpen ? 'is-open' : undefined}>
            <h3>
              <button
                type="button"
                aria-expanded={isOpen}
                aria-controls={`${base}-${i}`}
                onClick={() => setOpen(isOpen ? null : i)}
              >
                {tr(item.q[0], item.q[1])}
                {isOpen ? (
                  <Minus size={18} strokeWidth={1.4} aria-hidden="true" />
                ) : (
                  <Plus size={18} strokeWidth={1.4} aria-hidden="true" />
                )}
              </button>
            </h3>
            <div id={`${base}-${i}`} role="region" hidden={!isOpen}>
              <p>{tr(item.a[0], item.a[1])}</p>
            </div>
          </li>
        )
      })}
    </ul>
  )
}
