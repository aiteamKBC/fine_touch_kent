/* eslint-disable react-refresh/only-export-components -- route table module, not hot-refreshed */
import { lazy } from 'react'
import { createBrowserRouter, Navigate } from 'react-router-dom'
import { LangLayout } from '@/app/LangLayout'
import { preferredLang } from '@/lib/i18n-config'
import HomePage from '@/pages/KentHomePage'
import NotFoundPage from '@/pages/NotFoundPage'
import PlaceholderPage from '@/pages/PlaceholderPage'

const CollectionsPage = lazy(() => import('@/pages/CollectionIndexPage'))
const CollectionDetailPage = lazy(() => import('@/pages/CollectionEditorialPage'))
const ProductsPage = lazy(() => import('@/pages/CatalogPage'))
const SetsPage = lazy(() => import('@/pages/SetsPage'))
const ProductDetailPage = lazy(() => import('@/pages/ProductDetailPage'))
const PersonalizationPage = lazy(() => import('@/pages/PersonalizationPage'))
const CorporatePage = lazy(() => import('@/pages/CorporatePage'))
const AboutPage = lazy(() => import('@/pages/AboutPage'))
const ContactPage = lazy(() => import('@/pages/ContactPage'))
const CatalogueBookPage = lazy(() => import('@/pages/CatalogueBookPage'))
const CartPage = lazy(() => import('@/pages/CartPage'))
const CheckoutPage = lazy(() => import('@/pages/CheckoutPage'))
const OrderResultPage = lazy(() => import('@/pages/OrderResultPage'))
const MyOrdersPage = lazy(() => import('@/pages/MyOrdersPage'))
const ShowroomPage = lazy(() => import('@/pages/ShowroomPage'))

// Pages built in later phases (spec §14) render a placeholder so navigation never dead-ends.
const later = (path: string, titleKey: string) => ({
  path,
  element: <PlaceholderPage key={path} titleKey={titleKey} />,
})

// All public routes are prefixed with the language (spec §8).
export const router = createBrowserRouter([
  { path: '/', element: <Navigate to={`/${preferredLang()}`} replace /> },
  {
    path: '/:lang',
    element: <LangLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'collections', element: <CollectionsPage /> },
      { path: 'collections/:slug', element: <CollectionDetailPage /> },
      { path: 'sets', element: <SetsPage /> },
      { path: 'products', element: <ProductsPage /> },
      { path: 'products/:slug', element: <ProductDetailPage /> },
      { path: 'personalization', element: <PersonalizationPage /> },
      { path: 'corporate', element: <CorporatePage /> },
      { path: 'about', element: <AboutPage /> },
      { path: 'contact', element: <ContactPage /> },
      { path: 'catalogue', element: <CatalogueBookPage /> },
      { path: 'showroom', element: <ShowroomPage /> },
      { path: 'cart', element: <CartPage /> },
      { path: 'checkout', element: <CheckoutPage /> },
      { path: 'checkout/result', element: <OrderResultPage /> },
      { path: 'orders', element: <MyOrdersPage /> },
      later('legal/privacy', 'footer.privacy'), // Phase 5
      later('legal/shipping-returns', 'footer.shippingReturns'), // Phase 5
      later('legal/terms', 'footer.terms'), // Phase 5
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
