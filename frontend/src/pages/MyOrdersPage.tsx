import { ClipboardList, ArrowLeft, ArrowRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { BackButton } from '@/components/layout/BackButton'
import { formatPrice } from '@/lib/format'
import { lp, useLang } from '@/lib/useLang'
import { useMyOrders } from '@/stores/orders'

export default function MyOrdersPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const orders = useMyOrders((s) => s.orders)
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  return (
    <div className="container-k my-orders-page">
      <header className="my-orders-heading">
        <h1 className="page-title">{tr('طلباتي', 'My orders')}</h1>
        <BackButton fallback="/sets" />
      </header>
      <p>
        {tr(
          'الطلبات المحفوظة على هذا المتصفح. لو بتستخدم جهاز تاني، افتح رابط الطلب المرسل لك.',
          'Orders saved in this browser. On another device, open the order link you received.',
        )}
      </p>
      {orders.length ? (
        <ul className="my-orders-list">
          {orders.map((order) => (
            <li key={order.reference}>
              <Link
                className="order-v2-card my-orders-row"
                to={lp(
                  lang,
                  `/checkout/result?ref=${encodeURIComponent(order.reference)}&token=${encodeURIComponent(order.token)}`,
                )}
              >
                <ClipboardList size={24} aria-hidden="true" />
                <span>
                  <strong dir="ltr">{order.reference}</strong>
                  <small>
                    {new Date(order.createdAt).toLocaleDateString(
                      lang === 'ar' ? 'ar-EG' : 'en-GB',
                    )}
                  </small>
                </span>
                <span className="num">{formatPrice(Number(order.total), lang)}</span>
                <span>
                  {tr('تفاصيل ومتابعة الطلب', 'Details and tracking')}{' '}
                  <Arrow size={18} aria-hidden="true" />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <section className="order-v2-empty">
          <ClipboardList size={36} aria-hidden="true" />
          <h2>{tr('لا توجد طلبات محفوظة بعد', 'No saved orders yet')}</h2>
          <p>
            {tr(
              'بعد إتمام الطلب هتلاقيه هنا وتقدر تتابع حالته.',
              'After placing an order, you can find it here and track its progress.',
            )}
          </p>
          <Link className="k-btn k-btn-primary" to={lp(lang, '/sets')}>
            {tr('ابدأ التسوق', 'Start shopping')}
          </Link>
        </section>
      )}
    </div>
  )
}
