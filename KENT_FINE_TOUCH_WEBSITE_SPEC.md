# Kent Fine Touch — Website Build Specification

> **For the AI coding agent (Claude Code / Copilot / Cursor) reading this file:**
> This is the single source of truth for building the Kent Fine Touch website. Every decision below was already agreed with the client — **do not change the stack, scope, or design direction without asking**. Build in the phases listed in §14, and stop for review at the end of each phase. Anything listed in §15 (Out of Scope) must **not** be built now. Where a value is wrapped in `[BRACKETS]`, it is a placeholder: read it from the central config (§1), never hard-code it.

---

## Table of Contents

1. [Placeholders (edit in one place)](#1-placeholders-edit-in-one-place)
2. [Project Overview](#2-project-overview)
3. [Decisions Log](#3-decisions-log)
4. [Tech Stack & Architecture](#4-tech-stack--architecture)
5. [Repository Structure](#5-repository-structure)
6. [Design System (Dark + Light)](#6-design-system-dark--light)
7. [Layout Reference (from the Dribbble shot)](#7-layout-reference-from-the-dribbble-shot)
8. [Sitemap & Routes](#8-sitemap--routes)
9. [Page Specifications](#9-page-specifications)
10. [Data Models (Django)](#10-data-models-django)
11. [API Endpoints](#11-api-endpoints)
12. [Integrations](#12-integrations)
13. [SEO, Analytics, Accessibility, Performance, Security](#13-seo-analytics-accessibility-performance-security)
14. [Implementation Phases & Acceptance Criteria](#14-implementation-phases--acceptance-criteria)
15. [Out of Scope (Phase 2)](#15-out-of-scope-phase-2)
16. [Seed Catalog (from the supplied images)](#16-seed-catalog-from-the-supplied-images)
17. [Lifestyle Photography Slots](#17-lifestyle-photography-slots)
18. [Arabic & English UI Copy](#18-arabic--english-ui-copy)
19. [Deployment (Hostinger VPS KVM 4)](#19-deployment-hostinger-vps-kvm-4)

---

## 1. Placeholders (edit in one place)

All of these live in **one** place: the `SiteSettings` singleton in the Django admin (§10). The frontend reads them from `GET /api/settings/`. For local development, seed them from `backend/.env`.

| Key | Placeholder | Used in |
|---|---|---|
| Company legal name (AR) | `[COMPANY_NAME_AR]` (e.g. شركة كنت للمنتجات الخشبية والجلدية) | Footer, legal pages, emails, JSON-LD |
| Company legal name (EN) | `[COMPANY_NAME_EN]` (e.g. Kent Fine Touch) | Same |
| Founded year | `[FOUNDED_YEAR]` | About page, Craft section |
| Main phone | `[PHONE]` | Header, Footer, Contact |
| WhatsApp number (intl. format, no +) | `[WHATSAPP]` | Floating button, product pages, Contact |
| Sales email (receives notifications) | `[SALES_EMAIL]` | Email notifications |
| Public contact email | `[PUBLIC_EMAIL]` | Footer, Contact |
| Address (AR / EN) | `[ADDRESS_AR]` / `[ADDRESS_EN]` | Contact, Footer, JSON-LD |
| Google Maps embed URL | `[MAP_EMBED_URL]` | Contact |
| Working hours (AR / EN) | `[HOURS_AR]` / `[HOURS_EN]` | Contact |
| Facebook / Instagram / LinkedIn URLs | `[FACEBOOK_URL]` `[INSTAGRAM_URL]` `[LINKEDIN_URL]` | Footer |
| Free-shipping threshold (EGP) | `[FREE_SHIPPING_THRESHOLD]` | Cart, checkout |
| Trust stat 1 | `[STAT_OFFICES]` (e.g. +500 executive offices furnished) | Home trust section |
| Trust stat 2 | `[STAT_GOV_ENTITIES]` (e.g. +20 government entities) | Home trust section |
| Trust stat 3 | `[STAT_YEARS]` (years of craftsmanship) | Home trust section |
| Trust stat 4 | `[STAT_COUNTRIES]` (countries served) | Home trust section |
| Domain | `[DOMAIN]` | Deployment, SEO, emails |
| GA4 Measurement ID | `[GA4_ID]` | Analytics |
| Meta Pixel ID | `[META_PIXEL_ID]` | Analytics |
| Paymob keys | `[PAYMOB_SECRET_KEY]` `[PAYMOB_PUBLIC_KEY]` `[PAYMOB_HMAC_SECRET]` `[PAYMOB_INTEGRATION_IDS]` | `.env` only (never in admin UI) |
| Resend API key | `[RESEND_API_KEY]` | `.env` only |
| Sender address | `[FROM_EMAIL]` (e.g. no-reply@[DOMAIN]) | Emails |
| Product prices | `[PRICE]` | Seed data, set real values in admin |

Secrets (API keys, HMAC, DB password) go in `.env` files only and are **never** committed. Provide `.env.example` files.

---

## 2. Project Overview

**Client:** Kent Fine Touch (شركة كنت للمنتجات الخشبية والجلدية). It makes luxury executive desk sets: natural wood (walnut / mahogany tones), black leather, and gold-engraved nameplates.

**Audience:** ministers, heads of state and presidential offices, government entities, embassies, corporations, and business owners in **Egypt and the GCC** (Saudi Arabia, UAE, Kuwait, Qatar, Bahrain, Oman).

**The person who actually uses the site** is usually an office director, a protocol officer, or a procurement manager acting on behalf of a VIP. They are busy, formal, and want three things: to be **reassured** (quality, discretion), to see **what's available**, and to **request a quote fast**.

**Business model: hybrid.**
- **Primary:** a luxury catalog where every product has **"Request a Quote"** and **WhatsApp** buttons. Prices are hidden by default.
- **Secondary:** **direct purchase** (cart + Paymob checkout, or cash on delivery) for small items only, in **Egypt only**, and only when a product has `is_purchasable = true`.
- **Core differentiator:** **personalization**: engraving a name, a company logo, or an official state emblem. Comes with a live text preview on a nameplate.
- **Dedicated corporate / government path** for bulk orders, full office fit-outs, and emblem sets, with an optional **confidential order** flag.

**UX principles**
1. **Calm luxury.** Generous whitespace, few elements, slow and subtle motion. Nothing flashy.
2. **Two clicks to a quote** from any product.
3. **Arabic first (RTL)**, with English as a full mirror.
4. **Discretion** is part of the brand voice. Never show client names or emblems publicly.
5. **Formal tone** in all copy (Modern Standard Arabic, not colloquial).

---

## 3. Decisions Log

| # | Decision | Outcome |
|---|---|---|
| Q1 | Platform | Custom-built site, **no Shopify** |
| Q2 | Sales model | Hybrid: quote request is primary; direct purchase optional for small items |
| Q3 | Languages | **Arabic (RTL) default** + English, toggle in header |
| Q4 | Market | Egypt + GCC. EGP prices in Egypt; GCC = quote on request |
| Q5 | Personalization | Core, prominent feature with its own page + logo upload |
| Q6 | Visual identity | Keep the **layout structure** of the Dribbble reference; ship **both Dark and Light themes** in Kent's palette |
| Q7 | Catalog organization | Collections are primary on Home; tabs filter by product type |
| Q8 / Q12 | Corporate path | Dedicated page + full corporate request form (fields in §9.6) |
| Q9 | This file | One English spec for an AI agent; Arabic UI copy included |
| Q10 → Q31 / Q32 | Stack | **React (Vite, TypeScript) frontend + Django REST backend + PostgreSQL.** Payload and Next.js rejected. SEO is handled by Django-side meta injection (§4.3) |
| Q11 | Payments | **Paymob** (cards, wallets, Fawry/kiosk) + **Cash on Delivery**, Egypt only. GCC Tap Payments → Phase 2 |
| Q13 | Lead routing | Saved in admin with a status + email to sales + confirmation email to the customer. WhatsApp alerts → Phase 2 |
| Q14 | Personalization preview | Live **text** preview on a gold nameplate; logo upload without preview |
| Q15 | Pages | 10 page groups (§8) |
| Q16 | Imagery | Placeholder slots for lifestyle photos (§17); until then, renders on styled tiles |
| Q17 | Trust | Generic stats, **no government logos** |
| Q18 | Default theme | **Dark by default**, sun/moon toggle, remembered in localStorage |
| Q19 | Fonts | Amiri for all Arabic and English website UI (client decision, 2026-12-06) |
| Q20 | Variants | Wood/leather **finishes** per product, each with its own images; finishes managed in admin |
| Q21 | Product fields | Full field list in §10, including 3 toggles: `show_price`, `is_purchasable`, `is_personalizable` |
| Q22 | Shipping (Egypt) | Flat fee per governorate (admin-editable) + free shipping above `[FREE_SHIPPING_THRESHOLD]` |
| Q23 | Hosting | **Hostinger VPS KVM 4**, Docker Compose, everything on one server |
| Q24 | Analytics/SEO | GA4 + Meta Pixel + custom events; full bilingual SEO |
| Q25 | Admin roles | **Admin** (everything) and **Sales** (requests/orders + status only) |
| Q26 | Company data | Placeholders, centralized (§1) |
| Q27 | Transactional email | **Resend** via `django-anymail` |
| Q28 | Home section order | As in §9.1 |
| Q29 | Confidential orders | "Confidential request" checkbox. Visible to Admin only; never used in public material |
| Q30 | Phase 2 list | §15 |

---

## 4. Tech Stack & Architecture

### 4.1 Frontend (`/frontend`)
- **React 18 + TypeScript + Vite**
- **React Router v6** (data routers), with locale prefix routes `/:lang(ar|en)/...`
- **TanStack Query** for API data and caching
- **Tailwind CSS v3**: theme tokens as CSS variables (§6), `dir`-aware utilities (use logical properties: `ps-`, `pe-`, `ms-`, `me-`, `start-`, `end-`)
- **i18next + react-i18next**: JSON resource files `ar.json` / `en.json` (§18). The `<html lang dir>` attributes update when the language switches
- **React Hook Form + Zod** for all forms
- **Framer Motion**: subtle reveals only, respecting `prefers-reduced-motion`
- **Zustand** for the cart (persisted in localStorage) and the theme
- **react-helmet-async** for client-side `<title>` and meta (Django handles the crawler-facing version, §4.3)
- Fonts self-hosted via `@fontsource` packages (no Google Fonts CDN at runtime)
- Icons: `lucide-react`, thin stroke (1.25)

### 4.2 Backend (`/backend`)
- **Python 3.12, Django 5.x**
- **Django REST Framework** (public read API + form submission endpoints)
- **django-unfold**: modern admin theme (this is the client's dashboard)
- **django-modeltranslation**: `_ar` / `_en` fields for all content models
- **django-anymail[resend]**: transactional email
- **django-q2** (ORM broker, no Redis needed): background jobs for email sending and image processing
- **Pillow + django-imagekit**: generate WebP renditions (thumb 480, card 960, large 1600, zoom 2400)
- **django-cors-headers** (dev only), **django-ratelimit**, **django-environ**
- **PostgreSQL 16**
- **Gunicorn** behind **Nginx**
- Media (product images, customer uploads) stored on the VPS disk under `/srv/kent/media`. Customer uploads go in a **private** directory that is not publicly served (§13.5)

### 4.3 SEO strategy for a React SPA (decision Q32-b)
Crawlers (Google, Facebook, WhatsApp, LinkedIn) must receive real titles, descriptions, Open Graph tags, and content. Implement **server-side meta injection by Django**:

1. Vite builds `index.html` + assets. Copy `index.html` into Django templates as `spa_shell.html`, with these placeholders inside `<head>`: `{{ meta_title }}`, `{{ meta_description }}`, `{{ og_image }}`, `{{ canonical }}`, `{{ hreflang_links|safe }}`, `{{ json_ld|safe }}`. Also add a `<noscript>` block with `{{ seo_body|safe }}`: semantic HTML with the H1, description, and links for that page.
2. Nginx sends every non-asset, non-`/api`, non-`/admin` request to the Django view `spa_shell(request, path)`.
3. That view resolves the route (`/ar/products/<slug>`, `/en/collections/<slug>`, static pages), loads the object, fills the placeholders in the right language, and returns the shell with HTTP **404** for unknown slugs.
4. React hydrates nothing. It simply mounts and renders, and `react-helmet-async` keeps the meta in sync during client-side navigation.
5. Django serves `sitemap.xml` (both languages, with `hreflang` alternates) and `robots.txt`.

The result: shared product links show the correct image and title on WhatsApp and LinkedIn, and Google indexes every product in both languages.

### 4.4 Architecture diagram

```
                ┌──────────────────── Hostinger VPS (KVM 4) ─────────────────────┐
 Browser ──TLS──▶ Nginx                                                           │
                │  ├─ /assets/*        → static files (Vite build)                │
                │  ├─ /media/public/*  → product images (cached 30d)              │
                │  ├─ /api/*           → Gunicorn (Django REST)                   │
                │  ├─ /admin/*         → Gunicorn (Django Unfold admin)           │
                │  └─ everything else  → Gunicorn → spa_shell (meta injection)    │
                │                                                                 │
                │  Django ──▶ PostgreSQL 16                                       │
                │  django-q2 worker ──▶ Resend (email) · image renditions         │
                │  Django ◀──▶ Paymob (intention API + webhook)                   │
                └─────────────────────────────────────────────────────────────────┘
```

---

## 5. Repository Structure

```
kent-fine-touch/
├── README.md
├── docker-compose.yml            # prod: nginx, backend, worker, db
├── docker-compose.dev.yml        # dev: db only (run Vite + Django locally)
├── .env.example
├── nginx/
│   └── kent.conf
├── scripts/
│   ├── backup_db.sh              # daily pg_dump, keep 14 days
│   └── deploy.sh
├── backend/
│   ├── Dockerfile
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/                   # settings (base/dev/prod), urls, wsgi
│   ├── apps/
│   │   ├── core/                 # SiteSettings, TrustStat, spa_shell view, sitemap
│   │   ├── catalog/              # Collection, ProductType, Finish, Product, ProductImage
│   │   ├── leads/                # QuoteRequest, CorporateRequest, ContactMessage
│   │   ├── orders/               # Order, OrderItem, ShippingZone, Paymob
│   │   └── notifications/        # email templates + tasks
│   ├── templates/
│   │   ├── spa_shell.html
│   │   └── emails/               # ar/ + en/ HTML email templates
│   ├── seed/
│   │   └── images/               # ← unzip Kent-Shopify-Images.zip here
│   └── apps/catalog/management/commands/seed_catalog.py
└── frontend/
    ├── Dockerfile                # builds, outputs /dist to nginx volume
    ├── index.html
    ├── vite.config.ts
    ├── tailwind.config.ts
    ├── src/
    │   ├── main.tsx
    │   ├── app/router.tsx
    │   ├── styles/tokens.css     # §6 CSS variables
    │   ├── i18n/{index.ts, ar.json, en.json}
    │   ├── lib/{api.ts, analytics.ts, format.ts}
    │   ├── stores/{cart.ts, theme.ts}
    │   ├── components/
    │   │   ├── layout/           # Header, Footer, LangSwitch, ThemeToggle, WhatsAppFab
    │   │   ├── ui/               # Button, Tabs, Input, Select, FileDrop, Modal, Badge, Swatch
    │   │   ├── product/          # ProductTile, ProductGallery, FinishPicker, QuoteModal
    │   │   ├── personalization/  # NameplatePreview
    │   │   └── sections/         # Hero, EssentialGrid, CollectionsShowcase, ...
    │   └── pages/                # one file per route (§8)
    └── public/
        └── placeholders/         # lifestyle placeholders (§17)
```

---

## 6. Design System (Dark + Light)

### 6.1 Color tokens

Define them as CSS variables on `:root[data-theme="dark"]` and `:root[data-theme="light"]`. Tailwind maps to them (`bg-bg`, `text-fg`, `border-line`, and so on). **Dark is the default.** On first visit, set `data-theme="dark"` before paint (inline script in `index.html`) to avoid a flash.

| Token | Dark | Light | Usage |
|---|---|---|---|
| `--bg` | `#0E0D0C` | `#F6F2EC` | Page background |
| `--surface` | `#171513` | `#FFFFFF` | Cards, header on scroll, modals |
| `--surface-2` | `#211E1A` | `#EFE8DE` | Inputs, tabs track, subtle blocks |
| `--tile` | `#EDE8E1` | `#F1ECE5` | Product image tiles (both themes; see §6.5) |
| `--fg` | `#F3EEE6` | `#1A1714` | Primary text |
| `--fg-muted` | `#A39A8E` | `#6B6259` | Secondary text, captions |
| `--line` | `rgba(243,238,230,.12)` | `rgba(26,23,20,.12)` | Hairline borders, dividers |
| `--gold` | `#C9A45C` | `#9C7A35` | Accents, active tab underline, icons, thin rules |
| `--gold-soft` | `#E2C88F` | `#C9A45C` | Hover states, nameplate engraving gradient |
| `--walnut` | `#7A4A2A` | `#6B3F22` | Rare accent (badges, craft section) |
| `--danger` | `#E06C5A` | `#B3412F` | Form errors |
| `--success` | `#7FB08A` | `#3E7D4E` | Success states |

**Rules:**
- Gold is an **accent**: lines, icons, small caps labels, focus rings, the primary button border/fill. Never use gold for long body text.
- Primary button: dark theme = gold fill with `--bg` text; light theme = `--fg` fill with `--bg` text, gold underline on hover.
- Secondary button: transparent, 1px `--line` border, `--fg` text, gold border on hover.
- All text/background pairs must pass **WCAG AA** (4.5:1 body, 3:1 large text). Verify with a contrast checker during Phase 1.

### 6.2 Typography

Amiri is the permanent website typeface for Arabic and English (client decision, 2026-12-06).
Use `--font-site` in `frontend/src/styles/tokens.css`; `--font-body`, `--font-display`
and Tailwind families inherit it. New components must use these tokens, never hard-coded UI families.
Self-host Amiri regular (400), bold (700), and regular italic via `@fontsource/amiri`.

| Role | Family | Size (desktop / mobile) | Weight | Notes |
|---|---|---|---|---|
| Display (hero) | Amiri | 72 / 40 px, page-specific responsive scales | 700 | Line-height 1.3 EN / 1.5 AR |
| H1 | Amiri | 56 / 34 | 700 | Line-height 1.4 EN / 1.6 AR |
| H2 | Amiri | 40 / 28 | 700 | |
| H3 | Amiri | 28 / 22 | 700 | |
| Eyebrow / label | Amiri | 14 / 14 | 700 | No Arabic letter-spacing; line-height 1.8 |
| Body / fields | Amiri | 18 / 18 | 400 | Line-height 1.7 EN / 1.85 AR |
| Small | Amiri | 16 / 15 | 400 | |
| Buttons | Amiri | 16 / 16 | 700 | Line-height 1.7, wrapping labels, minimum height 48px |

Language selectors control rhythm and direction, not typeface. Allow controls to grow with text.
The Classic/Modern engraving preview is a product customization choice, independent of website UI;
its existing Amiri/Cormorant and IBM Plex Sans Arabic/Inter choices remain available.

### 6.3 Spacing, grid, radius, elevation
- 8px spacing scale. Section vertical padding: 128px desktop, 72px mobile.
- Container max width 1440px, side padding 48px desktop / 20px mobile, 12-column grid, 24px gutter.
- **Radius:** 2px for buttons and inputs, 4px for tiles and cards. Luxury means sharp, not bubbly. Pills only for filter tabs (999px), as in the reference.
- **Elevation:** no heavy shadows. Use hairline borders. One soft shadow token for modals only: `0 30px 80px rgba(0,0,0,.35)`.

### 6.4 Motion
- Section reveal: fade + 16px rise, 700ms, `cubic-bezier(.2,.7,.2,1)`, stagger 80ms. Once only.
- Image hover on tiles: scale 1.03 over 900ms.
- Header: transparent over the hero, becomes `--surface` with a hairline bottom border after 80px of scroll.
- Theme switch: 300ms color transition on `background-color, color, border-color` only.
- Everything off under `prefers-reduced-motion: reduce`.

### 6.5 Product imagery on both themes (important)
The supplied product renders have **pure white backgrounds**. To make them sit cleanly in both themes, render every product image inside a **tile** with `background: var(--tile)` and apply `mix-blend-mode: multiply` to the `<img>`. White becomes the tile color, so there are no hard white boxes in dark mode. The tile has 4px radius and generous inner padding (12%). This reproduces the soft grey product tiles in the Dribbble reference.
(Phase 2 option: background-removed transparent WebP files make the blend trick unnecessary.)

### 6.6 RTL rules
- `dir="rtl"` on `<html>` for Arabic. Use logical CSS properties only.
- Mirror directional icons (arrows, chevrons) with `rtl:-scale-x-100`. Never mirror logos, product images, or the clock.
- Numbers: Western digits (0-9) in both languages for prices, phones, and dimensions (clearer for GCC and international readers). Format prices with `Intl.NumberFormat('ar-EG' | 'en-EG', { numberingSystem: 'latn' })`.
- Carousels and sliders reverse direction in RTL.

---

## 7. Layout Reference (from the Dribbble shot)

Reproduce this structure from the reference ("DI — Luxury Furniture Ecommerce"), restyled with Kent's tokens:

1. **Header:** wordmark at the start; nav links in small caps beside it; at the end: language switch (`EN | ع`), theme toggle, search icon, cart icon (with count, only if the cart has items), and a thin outlined **"Request a Quote"** button.
2. **Full-bleed hero:** one large atmospheric interior photo. A collection label at the bottom start (like "Sofa Collection"), with a small arrow link. A **thin gold outline circle** (≈ 220px, 1px) floats over the image as a decorative motif with a tiny label inside. Kent uses it to point at the desk set ("Leyenda Collection").
3. **"Only the Essential, Always the Exceptional"** block: a two-line serif headline at the start, with the italic first word. Below it, a horizontal **pill tab bar** of product types. Below that, a **3-column product grid** of tiles. Each tile: image on a soft tile, name centered below, finish dots (●●●) below the name.
4. **Pagination dots** under the grid (on Home, replace them with a "View all" link).
5. **"Others Collection"** strip: a headline with a short paragraph beside it, then **3 large images** in a row (collections).
6. **"GET IN TOUCH"**: a huge typographic headline, a short form beside it, and contact details in a small grid.
7. **Footer:** minimal and multi-column on `--surface`.

---

## 8. Sitemap & Routes

All public routes are prefixed with the language. `/` redirects to `/ar` (or to `/en` when `Accept-Language` prefers English and no cookie is set).

| # | Page | Route | Notes |
|---|---|---|---|
| 1 | Home | `/:lang` | §9.1 |
| 2 | All Collections | `/:lang/collections` | §9.2 |
| 3 | Collection detail | `/:lang/collections/:slug` | §9.3 |
| — | All products (filterable) | `/:lang/products?type=&collection=` | Shares the grid component |
| 4 | Product detail | `/:lang/products/:slug` | §9.4 |
| 5 | Personalization | `/:lang/personalization` | §9.5 |
| 6 | Corporate & Government | `/:lang/corporate` | §9.6 |
| 7 | About Kent | `/:lang/about` | §9.7 |
| 8 | Contact | `/:lang/contact` | §9.8 |
| 9 | Cart / Checkout / Result | `/:lang/cart`, `/:lang/checkout`, `/:lang/checkout/result` | §9.9 |
| 10 | Legal | `/:lang/legal/privacy`, `/:lang/legal/shipping-returns`, `/:lang/legal/terms` | §9.10, content editable in admin |
| — | 404 | any unknown route | Elegant, with links back to Collections and Contact |

**Global elements on every page:** Header, Footer, a floating WhatsApp button (bottom end, gold outline circle, opens `https://wa.me/[WHATSAPP]?text=` with the page URL prefilled), and a cookie notice (minimal bar, "Accept / Necessary only").

---

## 9. Page Specifications

### 9.1 Home (section order is fixed — decision Q28)

1. **Hero** (full viewport height, min 640px)
   - Background: lifestyle slot `HERO_MAIN` (§17). Until it exists, show the render `Shopify-leyenda-14.jpg` centered on a dark radial-gradient stage (`--surface` → `--bg`), with a subtle gold floor reflection line.
   - Eyebrow: "KENT FINE TOUCH · Since [FOUNDED_YEAR]"
   - Headline (AR): **الأناقة التي تليق بصاحب القرار** / (EN): **Elegance Worthy of the Decision-Maker**
   - Sub (AR): أطقم مكتب فاخرة من الخشب الطبيعي والجلد، تُصنع وتُخصَّص لمكاتب القيادات والجهات الرسمية.
   - Sub (EN): Luxury desk sets in natural wood and leather, crafted and personalized for leaders' offices and official institutions.
   - Buttons: **Primary** "استكشف المجموعات / Explore Collections" → `/collections`. **Secondary** "طلب مؤسسي / Corporate Request" → `/corporate`.
   - Decorative gold outline circle (from §7) with the label "Leyenda" linking to that collection.
   - Scroll cue at the bottom center: a thin animated line.

2. **The Essential Grid**
   - H2 (EN): "*Only* the Essential, / Always the Exceptional". (AR): "لا شيء سوى الجوهر، / ودائمًا الاستثنائي".
   - Pill tabs = `ProductType` list (§16), plus a first tab "الكل / All". Clicking a tab filters the grid client-side (fetch `?type=`).
   - 3-column grid (2 on tablet, 1 on mobile, with 2-column compact tiles on mobile ≥ 375px), showing 6 products.
   - Tile: image tile → name → finish swatches (max 3 dots, "+n" if more). On hover: a second image (if any) crossfades in, and a thin "عرض / View" label slides in.
   - "عرض كل المنتجات / View All Products" link → `/products`.

3. **Collections Showcase** (the "Others Collection" pattern)
   - H2: "المجموعات / The Collections", with a short paragraph beside it.
   - 5 collections: a large lead card (Leyenda) + 4 cards. Desktop layout: 1 large + 2×2. Each card: hero image of the collection set, name in serif, a one-line descriptor, and the piece count ("١٤ قطعة / 14 pieces").

4. **Personalization Teaser**
   - Two columns: the left has the copy, the right has a **mini live nameplate preview** (same component as §9.5, compact mode, with a text input under it).
   - H2: "بصمتكم… محفورة بالذهب / Your Mark, Engraved in Gold"
   - Body: we engrave names, titles, company logos, and official emblems.
   - CTA: "صمّم لوحتك / Design Your Nameplate" → `/personalization`.

5. **Craft & Materials**
   - 3 columns, each with a macro image slot (§17 `CRAFT_WOOD`, `CRAFT_LEATHER`, `CRAFT_GOLD`) and a short title and paragraph:
     - خشب طبيعي منتقى / Selected Natural Wood
     - جلد فاخر بخياطة يدوية / Fine Hand-Stitched Leather
     - حفر ذهبي دقيق / Precision Gold Engraving

6. **Trust Stats**
   - 4 large numerals in serif gold with labels (`TrustStat` model; values from §1). Count-up animation once when in view.
   - Line below: "نعتز بثقة جهات حكومية ومؤسسات كبرى في مصر والخليج — ونحترم خصوصيتها." / "Trusted by government bodies and leading institutions across Egypt and the Gulf — and we honor their privacy."
   - **No logos.**

7. **Corporate & Government Band**
   - Full-width `--surface` band. A lifestyle slot on one side (`CORPORATE_BOARDROOM`), and on the other: an H2, 3 bullet benefits (bulk orders · full office fit-out · official emblem sets), and a CTA → `/corporate`.

8. **Get in Touch**
   - Giant headline "تواصل معنا / GET IN TOUCH" (display size, spanning the width).
   - Short form: name, phone, message → `POST /api/contact/`. Next to it: phone, WhatsApp, email, address, and hours in a 2×2 grid.

9. **Footer**
   - Columns: brand blurb + socials · Collections · Company (About, Corporate, Personalization, Contact) · Legal · Contact details.
   - Bottom row: © year, company name, language switch, theme toggle.

### 9.2 All Collections
- Page hero (short, 50vh) with a lifestyle slot `COLLECTIONS_HERO`.
- 5 large alternating rows (image on one side, text on the other; the side swaps each row): name, descriptor, piece count, 3 thumbnail pieces, and two buttons, "عرض المجموعة / View Collection" and "اطلب عرض سعر / Request a Quote" (opens QuoteModal pre-filled with the collection).

### 9.3 Collection Detail
- Hero: the collection's main set image on a stage, name, and story paragraph.
- Sticky sub-bar: pill tabs by product type (only types present in this collection) + a finish filter.
- Grid of the collection's pieces (same tile).
- "The complete set" block: the full-set product with a prominent **Request a Quote for the Full Set** CTA.
- "Personalize this collection" mini block → `/personalization?collection=slug`.
- Other collections strip (3 cards).

### 9.4 Product Detail
Two columns on desktop (gallery 7/12, info 5/12, info sticky). Stacked on mobile.

**Gallery:** a large tile image, thumbnails below, click to open a fullscreen zoom (pinch-zoom on mobile). Images switch with the selected finish.

**Info column, in order:**
1. Breadcrumb: Home / Collection / Product
2. Collection name (eyebrow, gold), linked
3. Product name (H1)
4. Price block:
   - If `show_price` is true and the user's country is Egypt (default; no geo-detection, just show EGP): `EGP 1,250`
   - Otherwise: "السعر عند الطلب / Price on request"
5. Short description
6. **Finish picker:** swatch circles (image or hex), with the selected finish's name shown
7. If `is_personalizable`: a checkbox "أضف تخصيصًا / Add personalization" that expands into the inline nameplate preview (text line 1, line 2, font style: Classic/Modern) + optional logo upload
8. **Actions:**
   - Always: **"اطلب عرض سعر / Request a Quote"** (primary) → QuoteModal pre-filled with product, finish, and personalization
   - If `is_purchasable` and `show_price`: **quantity stepper + "أضف إلى السلة / Add to Cart"** (secondary)
   - Always: **WhatsApp** link "استفسر عبر واتساب / Ask on WhatsApp", prefilled with the product name + URL
9. Accordions: الخامات / Materials · المقاسات / Dimensions · العناية / Care · الشحن والتوصيل / Shipping
10. Reassurance row (3 icons): ضمان الجودة / Quality guaranteed · تغليف فاخر / Luxury gift packaging · سرية تامة / Full discretion

**Below:** "Completes the set": related products (manual relation, falls back to the same collection).

**QuoteModal** (used site-wide): fields are name*, phone*, email, organization, country* (select: Egypt + GCC + Other), quantity, message, plus a hidden context (product, finish, personalization payload, page URL) → `POST /api/quotes/`. On success, an elegant inline success state with a reference number (`KQ-2026-000123`) and a WhatsApp follow-up link.

### 9.5 Personalization
- Hero: "بصمتكم… محفورة بالذهب / Your Mark, Engraved in Gold" with a lifestyle slot `PERSONALIZATION_HERO` (macro of gold engraving).
- **What we personalize** (4 cards): name and title nameplates · company logo engraving · official state or ministry emblems · gift boxes with dedication.
- **Live preview studio** (the centerpiece):
  - Left: the `NameplatePreview` component. An SVG nameplate modeled on `Shopify-leyenda-nameplate.jpg`: dark wood base, a brushed-gold plate with an arched top, and a thin border ornament. The text renders in engraved gold: a linear gradient `--gold-soft` → `--gold` → `#8C6A2B`, a 0.5px inner dark stroke, and a subtle top highlight.
  - Right: controls. Line 1 (max 32 chars), Line 2 (max 40 chars), language auto-detected per line (RTL/LTR per line), style: **Classic** (Amiri / Cormorant) or **Modern** (IBM Plex Sans Arabic / Inter), plate base: wood finish list. Auto-fit the text size to the plate width.
  - Logo upload (PNG, JPG, SVG, PDF, AI, EPS; max 10 MB) with a note: "سيقوم فريق التصميم بإرسال بروفة رقمية للاعتماد قبل التنفيذ / Our design team will send a digital proof for approval before production." No logo preview in Phase 1.
  - CTA: "أرسل طلب التخصيص / Submit Personalization Request" → QuoteModal with the personalization payload (including a PNG snapshot of the preview, rendered from the SVG client-side and attached as a file).
- **Process** (4 steps): اختيار القطع → إرسال النص أو الشعار → بروفة للاعتماد → التنفيذ والتسليم / Choose pieces → Send text or emblem → Approve the proof → Production & delivery.
- FAQ accordion (lead time, minimum quantity, file formats, revisions).

### 9.6 Corporate & Government (`/corporate`)
- Hero: "تجهيز مكاتب القيادات والمؤسسات / Furnishing the Offices of Leaders and Institutions", with the lifestyle slot `CORPORATE_HERO`.
- 3 service blocks: **طلبات بالكمية / Bulk Orders** · **تجهيز مكاتب كاملة / Complete Office Fit-Outs** · **أطقم بالشعار الرسمي / Official Emblem Sets**.
- Discretion statement block with a gold seal icon: "نتعامل مع كل طلب مؤسسي بسرية تامة. لا نعرض أسماء عملائنا ولا شعاراتهم دون إذن رسمي." / "Every institutional order is handled in strict confidence. We never display client names or emblems without formal permission."
- **Corporate Request Form** (decision Q12). Multi-step on mobile, single column on desktop:

| Field | Type | Required |
|---|---|---|
| Organization / entity name — اسم الجهة / الشركة | text | ✔ |
| Contact person name — اسم المسؤول | text | ✔ |
| Job title — المسمى الوظيفي | text | ✔ |
| Mobile — رقم الموبايل | tel (intl. input, default +20) | ✔ |
| Email — البريد الإلكتروني | email | ✔ |
| Country — الدولة | select (Egypt, KSA, UAE, Kuwait, Qatar, Bahrain, Oman, Other) | ✔ |
| Governorate / City — المحافظة / المدينة | select for Egypt, text otherwise | ✔ |
| Number of offices — عدد المكاتب | number ≥ 1 | ✔ |
| Preferred collection — المجموعة المطلوبة | select (collections + "Not decided") | — |
| Personalization type — نوع التخصيص | multi-select: Name · Company logo · Official emblem · None | — |
| Logo / emblem upload — رفع الشعار | file(s), max 3 × 10 MB | — |
| Required delivery date — الموعد المطلوب | date (≥ today + 7) | — |
| Notes — ملاحظات | textarea | — |
| **Confidential request — طلب سري** | checkbox + help text | — |
| Consent to privacy policy | checkbox | ✔ |

  On submit: `POST /api/corporate-requests/` (multipart) → success screen with the reference `KC-2026-000045` and the line "سيتواصل معكم أحد مستشارينا خلال يوم عمل واحد / One of our advisors will contact you within one business day."
- "Our process for institutions" timeline: consultation → proposal and samples → proof approval → production → delivery and installation.

### 9.7 About Kent
- Story hero (slot `ABOUT_WORKSHOP`), the heritage paragraph with `[FOUNDED_YEAR]`, values (craft, discretion, timelessness), a materials deep dive, and a workshop gallery (slots). Content editable in admin (`Page` model with rich text, AR/EN).

### 9.8 Contact
- Giant "GET IN TOUCH / تواصل معنا" headline, a contact form (name*, phone*, email, subject select: General / Quote / Corporate / After-sales, message*), a details grid, a map embed (`[MAP_EMBED_URL]`, loaded on click for privacy and performance), and a WhatsApp CTA.

### 9.9 Cart & Checkout (Egypt only, small items)
- **Cart drawer** slides in from the end side after "Add to Cart", plus a full `/cart` page. Line items show image, name, finish, personalization summary, qty stepper, line total, and remove. A free-shipping progress bar appears if `[FREE_SHIPPING_THRESHOLD]` > 0.
- **Checkout** (single page, guest only): contact (name, phone, email) → shipping address (governorate select → fee from `ShippingZone`, city, address lines, notes) → payment method radio: **Pay online (Paymob)** · **Cash on Delivery** → order summary → "تأكيد الطلب / Place Order".
- Banner: if the user picks a non-Egypt country anywhere, show "الشراء المباشر متاح داخل مصر حاليًا — اطلب عرض سعر للخليج / Direct purchase is currently available in Egypt; please request a quote for GCC delivery."
- **The server recalculates all prices and fees.** Never trust client totals.
- Paymob flow: §12.1. The result page reads the order status from the API (`pending` / `paid` / `failed`) and shows the matching message, with a retry option on failure.
- Order confirmation email to the customer + a notification to `[SALES_EMAIL]`.

### 9.10 Legal pages
Privacy Policy (including data handling for uploaded logos and confidential requests), Shipping & Returns (personalized items are non-returnable unless defective), Terms. Rich-text content from the admin (`Page` model). Provide sensible placeholder text marked `[LEGAL REVIEW REQUIRED]`.

---

## 10. Data Models (Django)

All `name`, `description`, `story`, `title`, and `body`-type fields are translated with **modeltranslation** (`_ar`, `_en`). Arabic is the fallback language. Every model gets `created_at` / `updated_at`.

```python
# apps/core
class SiteSettings(SingletonModel):       # all §1 non-secret placeholders
    company_name, founded_year, phone, whatsapp, sales_email, public_email,
    address, map_embed_url, hours, facebook_url, instagram_url, linkedin_url,
    free_shipping_threshold: Decimal, default_og_image: Image

class TrustStat(Model):  value: str ("+500"), label (tr), order: int
class Page(Model):       slug (about|privacy|shipping-returns|terms), title (tr), body (tr, rich text), seo_title (tr), seo_description (tr)
class MediaSlot(Model):  key (HERO_MAIN, CRAFT_WOOD, ...), image, alt (tr)   # §17 — editable lifestyle images

# apps/catalog
class Collection(Model):
    slug, name (tr), descriptor (tr), story (tr), hero_image, cover_image,
    order: int, is_featured: bool, is_active: bool, seo_title (tr), seo_description (tr)

class ProductType(Model):  slug, name (tr), order          # tabs
class Finish(Model):       slug, name (tr), swatch_hex, swatch_image (opt), order   # Q20, admin-managed

class Product(Model):
    slug, name (tr), short_description (tr), description (tr),
    collection: FK(Collection), product_type: FK(ProductType),
    materials (tr), dimensions (tr), care (tr),
    finishes: M2M(Finish), default_finish: FK(Finish, null),
    price_egp: Decimal(null), show_price: bool=False,
    is_purchasable: bool=False, is_personalizable: bool=False,
    is_full_set: bool=False, piece_count: int(null),
    related_products: M2M('self', symmetrical=False, blank=True),
    order: int, is_active: bool, seo_title (tr), seo_description (tr)
    # validation: is_purchasable requires show_price=True and price_egp set

class ProductImage(Model):
    product: FK, finish: FK(Finish, null),  # null = applies to all finishes
    image, alt (tr), order, is_primary: bool

# apps/leads
class LeadStatus(TextChoices): NEW, CONTACTED, PROPOSAL_SENT, WON, LOST

class QuoteRequest(Model):
    reference ("KQ-YYYY-NNNNNN"), name, phone, email, organization, country,
    quantity, message, product: FK(null), collection: FK(null), finish: FK(null),
    personalization: JSON (line1, line2, style, base_finish), personalization_preview: File(private),
    logo_files: (related LeadFile), page_url, language, utm: JSON,
    status: LeadStatus, internal_notes, assigned_to: FK(User, null)

class CorporateRequest(Model):
    reference ("KC-YYYY-NNNNNN"), organization, contact_name, job_title, phone, email,
    country, city, offices_count, preferred_collection: FK(null),
    personalization_types: ArrayField, required_date: Date(null), notes,
    is_confidential: bool, consent: bool, language, utm: JSON,
    status: LeadStatus, internal_notes, assigned_to: FK(User, null)

class LeadFile(Model):  generic FK to QuoteRequest|CorporateRequest, file (PRIVATE storage), original_name, size
class ContactMessage(Model): name, phone, email, subject, message, language, status, internal_notes

# apps/orders
class ShippingZone(Model):  governorate (tr), fee_egp, is_active, order    # seed 27 Egyptian governorates
class Order(Model):
    reference ("KO-YYYY-NNNNNN"), name, phone, email, governorate: FK(ShippingZone),
    city, address_line1, address_line2, notes,
    subtotal, shipping_fee, total, currency="EGP",
    payment_method (PAYMOB|COD), payment_status (PENDING|PAID|FAILED|REFUNDED),
    fulfillment_status (NEW|PROCESSING|SHIPPED|DELIVERED|CANCELLED),
    paymob_intention_id, paymob_transaction_id, language, utm: JSON
class OrderItem(Model): order: FK, product: FK, finish: FK(null), qty, unit_price, personalization: JSON
```

### 10.1 Admin (django-unfold)
- **Dashboard home:** cards for new quote requests, new corporate requests, today's orders, and unpaid COD orders. A table of the latest 10 leads.
- Sidebar groups: **Catalog** (Collections, Products, Types, Finishes) · **Leads** (Quote Requests, Corporate Requests, Contact Messages) · **Orders** (Orders, Shipping Zones) · **Content** (Pages, Trust Stats, Media Slots, Site Settings) · **Users**.
- Product admin: tabs (General · Arabic · English · Pricing & Toggles · Images · SEO), inline images with drag-to-reorder, a finish filter, and list toggles editable inline (`show_price`, `is_purchasable`, `is_active`).
- Leads admin: list filters by status, country, and date; a status changeable inline; a CSV export action; private files downloadable via an authenticated view only.

### 10.2 Roles (decision Q25)
- **Admin** group: full access.
- **Sales** group: view + change **status, internal_notes, assigned_to** only on QuoteRequest, CorporateRequest, ContactMessage, Order. No access to Catalog, Content, Settings, or Users. No delete.
- **Confidential rule (Q29):** override `get_queryset` in `CorporateRequestAdmin` so that requests with `is_confidential=True` are visible **only to superusers and the Admin group**. Sales users never see them, and they are excluded from Sales-visible dashboard counts and from CSV exports run by Sales. Confidential files are only downloadable by Admin. Show a gold "سري / Confidential" badge in the list.

---

## 11. API Endpoints

Base: `/api/`. JSON. Read endpoints are public and cached (`Cache-Control: public, max-age=300`). Language comes from `?lang=ar|en` (default `ar`). Responses return already-localized fields (`name`, not `name_ar`).

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/settings/` | Public site settings + trust stats + media slots |
| GET | `/collections/` | List (ordered) |
| GET | `/collections/:slug/` | Detail + product types present + products |
| GET | `/product-types/` | Tabs |
| GET | `/finishes/` | Finish list |
| GET | `/products/?type=&collection=&featured=&page=` | Paginated list (12 per page) |
| GET | `/products/:slug/` | Detail incl. images grouped by finish and related products |
| GET | `/shipping-zones/` | Governorates + fees |
| GET | `/pages/:slug/` | Legal / About content |
| POST | `/quotes/` | multipart; returns `{reference}` |
| POST | `/corporate-requests/` | multipart; returns `{reference}` |
| POST | `/contact/` | JSON; returns `{ok:true}` |
| POST | `/orders/` | Creates an order (server-side pricing). Returns `{reference, payment_method, checkout_url?}` |
| GET | `/orders/:reference/status/?token=` | Result page polling (signed token returned at creation) |
| POST | `/payments/paymob/webhook/` | Paymob transaction callback (HMAC-verified) |

All POST endpoints: rate limit **5/min per IP**, a honeypot field, server-side validation mirroring the Zod schemas, and localized error messages.

---

## 12. Integrations

### 12.1 Paymob (Egypt) — decision Q11
- Use Paymob's current **Intention API + Unified Checkout** (check the latest Paymob developer docs at build time; endpoints and field names change).
- Flow: `POST /api/orders/` with `payment_method=PAYMOB` → Django recalculates totals → creates the Paymob intention (amount in piasters, billing data, items, `special_reference = order.reference`, redirection URL = `https://[DOMAIN]/{lang}/checkout/result?ref=…&token=…`) → returns the `checkout_url` → the frontend redirects there.
- **Webhook** (`/api/payments/paymob/webhook/`): verify the HMAC with `[PAYMOB_HMAC_SECRET]`, make it idempotent on the transaction ID, and set `payment_status` → send emails (via django-q2).
- The redirect result is **informational only**. Only the webhook marks an order as PAID.
- COD: the order is created with `payment_status=PENDING` and `payment_method=COD`, and emails are sent immediately.
- Test mode in development, with Paymob test integration IDs in `.env`.

### 12.2 Resend email — decision Q27
- `django-anymail` with the Resend backend. Sender `[FROM_EMAIL]`. Verify the domain in Resend (SPF/DKIM DNS records documented in the README).
- All emails are sent from django-q2 tasks (never block the request).
- Bilingual HTML templates (the customer's language), with a simple luxury layout: dark header with the gold wordmark, serif headings, and a plain-text alternative.

| Trigger | To | Template |
|---|---|---|
| Quote request | Customer (if email) | `quote_received` — reference, summary, "we'll contact you within one business day" |
| Quote request | `[SALES_EMAIL]` | `sales_new_quote` — all fields + admin link |
| Corporate request | Customer | `corporate_received` |
| Corporate request | `[SALES_EMAIL]` | `sales_new_corporate` — **if confidential: subject "طلب مؤسسي سري جديد" and NO organization name or details in the email body, only the reference + admin link** |
| Contact message | `[SALES_EMAIL]` | `sales_new_contact` |
| Order placed (COD) / paid (Paymob) | Customer + sales | `order_confirmation` / `sales_new_order` |
| Payment failed | Customer | `payment_failed` with a retry link |

### 12.3 WhatsApp
- Click-to-chat links only (`wa.me`) in Phase 1, prefilled in the user's language with context: page title + URL (+ product/finish).

---

## 13. SEO, Analytics, Accessibility, Performance, Security

### 13.1 SEO
- Django meta injection (§4.3) on every route. Unique title and description per page and language. Title pattern: `{Page} | Kent Fine Touch — كنت فاين تاتش`.
- `hreflang` ar/en/x-default (x-default → ar). Canonical URLs.
- JSON-LD: `Organization` (sitewide), `BreadcrumbList`, `Product` (with `offers` **only** when `show_price` is true; otherwise omit price), `CollectionPage`.
- Clean slugs in English (`/ar/products/filora-desk-pad`). Arabic slugs are not needed.
- `sitemap.xml` (products, collections, pages, both languages) and `robots.txt` (disallow `/admin`, `/api`, `/checkout`, `/cart`).
- Image `alt` text in both languages from the admin.

### 13.2 Analytics (decision Q24)
- GA4 (`[GA4_ID]`) + Meta Pixel (`[META_PIXEL_ID]`), loaded **after** cookie consent. In "Necessary only" mode, load neither.
- `lib/analytics.ts` exposes `track(event, params)`, which fans out to both tools.

| Event | When | Key params |
|---|---|---|
| `view_item` / `ViewContent` | Product page view | product slug, collection |
| `select_finish` | Finish change | product, finish |
| `quote_open` | QuoteModal opened | source page, product |
| `generate_lead` / `Lead` | Quote / corporate / contact submitted | form type, country (never PII) |
| `personalization_preview` | User typed in the preview (debounced, once per session) | — |
| `add_to_cart` / `AddToCart` | Add to cart | product, value |
| `begin_checkout` / `InitiateCheckout` | Checkout page | value |
| `purchase` / `Purchase` | Result page with status `paid` or COD placed | value, reference |
| `whatsapp_click` / `Contact` | Any WhatsApp link | source |
| `language_switch`, `theme_switch` | Toggles | new value |

- Capture UTM parameters on landing (sessionStorage) and send them with every lead and order.

### 13.3 Accessibility (WCAG 2.2 AA)
- Keyboard-navigable everything: tabs (`role="tablist"` with arrow keys), modal focus trap + Esc, visible gold focus ring (2px offset).
- Form labels, error text linked via `aria-describedby`, and `aria-live` for success/error states.
- Swatches have accessible names (finish name). Images have alt text. The decorative circle and lines get `aria-hidden`.
- Respect reduced motion. Minimum tap target 44px.

### 13.4 Performance targets
- Lighthouse mobile: **Performance ≥ 90, Accessibility ≥ 95, SEO = 100, Best Practices ≥ 95**.
- LCP < 2.5s on 4G. Hero image preloaded as responsive WebP/AVIF. Fonts subset (Arabic + Latin), `font-display: swap`, and the 2 heading fonts preloaded.
- Route-level code splitting (`React.lazy`) for checkout, personalization studio, and admin-only nothing.
- Images through renditions (`srcset`), `loading="lazy"` below the fold. Nginx gzip/brotli + long cache for hashed assets.

### 13.5 Security & privacy
- HTTPS only (Let's Encrypt), HSTS, secure cookies, CSRF for forms (DRF session-less endpoints use a CSRF token from `GET /api/csrf/`, or a same-site + Origin check).
- **Customer uploads** (logos, emblems, preview snapshots) go in `/srv/kent/media/private/`. They are **not** served by Nginx, only through an authenticated Django view for staff. Validate MIME + extension, cap size, randomize file names, and never render uploaded SVGs inline (serve as an attachment).
- Rate limiting + honeypot on all forms (§11). Optionally add Cloudflare Turnstile later if spam appears.
- Admin at a non-default path (`/[ADMIN_PATH]/`, from `.env`), strong passwords, and django-axes for login lockout.
- Daily DB backups (§19), with 14-day retention. Weekly VPS snapshots from Hostinger.
- The privacy policy explicitly covers confidential requests and uploaded emblems.

---

## 14. Implementation Phases & Acceptance Criteria

> Agent: complete one phase, run it, show the result, then wait for approval.

**Phase 0 — Scaffolding**
- Monorepo per §5, Docker Compose dev DB, Django project with apps, Vite + React + TS + Tailwind, ESLint/Prettier, Ruff/Black, `.env.example`s, README with run steps.
- ✅ `docker compose -f docker-compose.dev.yml up` + `python manage.py runserver` + `npm run dev` all work. The Vite dev server proxies `/api` to Django.

**Phase 1 — Design system & shell**
- Tokens (§6) for both themes, fonts, the Tailwind config, the theme toggle (dark default, persisted, no flash), language switch + RTL/LTR, Header, Footer, WhatsApp FAB, cookie notice, base UI components (Button, Tabs, Input, Select, FileDrop, Modal, Swatch, Accordion), and a `/ar/_styleguide` dev-only page showing all of them in both themes and both directions.
- ✅ The style guide looks right in all 4 combinations (dark/light × ar/en). Contrast checks pass.

**Phase 2 — Catalog backend + seed**
- Models §10 (catalog + core), modeltranslation, the Unfold admin with tabs, roles, read APIs §11, image renditions, and the `seed_catalog` command (§16), which imports images from `backend/seed/images/`.
- ✅ The admin shows 5 collections and all seeded products with images. The APIs return localized JSON.

**Phase 3 — Public catalog pages**
- Home (sections 1-3, 6, 9), All Collections, Collection Detail, Products list, Product Detail (without cart), QuoteModal wired to `POST /api/quotes/`, and emails via Resend.
- ✅ A quote submitted from the product page appears in the admin with status NEW, and both emails arrive.

**Phase 4 — Personalization**
- The `NameplatePreview` SVG component (compact + studio modes), the Personalization page, the PNG snapshot attached to the quote, and logo uploads to private storage.
- ✅ Arabic and English text render correctly and auto-fit. Uploaded files are downloadable only by logged-in staff.

**Phase 5 — Corporate path & content pages**
- The Corporate page + form + the confidential logic (admin visibility, sanitized email), About, Contact, Legal pages, and Home sections 4, 5, 7, 8.
- ✅ A confidential request is invisible to a Sales user and its email contains no organization name.

**Phase 6 — Cart, checkout, Paymob, COD**
- Cart store + drawer, the checkout page, shipping zones (seed 27 governorates with a placeholder fee of `[SHIPPING_FEE]`), the order API with server pricing, the Paymob intention + webhook, the result page, and emails.
- ✅ A test card payment in Paymob test mode marks the order PAID via the webhook. A COD order sends emails. Tampered client prices are ignored.

**Phase 7 — SEO, analytics, polish**
- The `spa_shell` meta injection, sitemap/robots, JSON-LD, GA4 + Pixel after consent, all §13.2 events, the 404 page, motion polish, and a Lighthouse pass.
- ✅ `curl` of a product URL returns the correct `<title>` and `og:image` in both languages. Lighthouse meets the §13.4 targets. The WhatsApp link preview shows the product image.

**Phase 8 — Deployment**
- The production compose file, Nginx config, SSL, backups, and deploy script per §19.
- ✅ The site is live on `[DOMAIN]` over HTTPS, a backup file is created by cron, and the admin is reachable at `[ADMIN_PATH]`.

---

## 15. Out of Scope (Phase 2)

**Do not build these now.** Leave clean extension points only.
- GCC online payments (Tap Payments) and GCC currencies
- WhatsApp Business API notifications to the sales team
- Public portfolio / past projects gallery
- Customer accounts, login, and order tracking
- Live logo/emblem preview on the nameplate
- Background-removed product images (transparent WebP)
- Turnstile/CAPTCHA (unless spam appears)
- Blog / news

---

## 16. Seed Catalog (from the supplied images)

Unzip `Kent-Shopify-Images.zip` into `backend/seed/images/`, keeping its two folders. `seed_catalog` must be **idempotent** (upsert by slug). All prices are `null` with `show_price=False` unless noted. Real prices are entered later in the admin.

### 16.1 Product types (tabs, in order)
| slug | AR | EN |
|---|---|---|
| full-sets | أطقم كاملة | Full Sets |
| desk-pads | دسك باد | Desk Pads |
| nameplates | لوحات الأسماء | Nameplates |
| pen-holders | حوامل الأقلام | Pen Holders |
| trays-files | صواني وحوامل ملفات | Trays & File Holders |
| boxes | علب وصناديق | Boxes |
| accessories | إكسسوارات | Accessories |

### 16.2 Finishes (initial)
| slug | AR | EN | hex |
|---|---|---|---|
| walnut-black | جوز طبيعي مع جلد أسود | Walnut & Black Leather | `#8A5A36` |
| mahogany-black | ماهوجني مع جلد أسود | Mahogany & Black Leather | `#5E2C1C` |
| black-gold | أسود مع ذهبي | Black & Gold | `#1B1A18` |

### 16.3 Collections
| slug | Name | AR descriptor | EN descriptor | Cover image | Pieces |
|---|---|---|---|---|---|
| leyenda | Leyenda · ليندا | حضور رئاسي بلوحة اسم ذهبية | A presidential presence with a gold nameplate | `Shopify-Images/Shopify-leyenda-14.jpg` | 14 |
| filora | Filora · فيلورا | خطوط ناعمة وخشب دافئ | Soft lines, warm wood | `Shopify-Images/Shopify-filora.jpg` | 12 |
| cardian | Cardian · كارديان | هندسة عصرية بلمسة كلاسيكية | Modern geometry, classic touch | `Shopify-Images/Shopify-cardian-pino.jpg` | — |
| lilac | Lilac · ليلاك | أناقة متكاملة بساعة مكتب | Complete elegance with a desk clock | `Shopify-Images/Shopify-lilac.jpg` | — |
| trust | Trust · ترست | الوقار في أبسط صوره | Dignity in its simplest form | `Shopify-Images/Shopify-trust.jpg` | — |

(Arabic transliterations of the collection names are placeholders. Confirm them with the client.)

### 16.4 Products

**Filora** (folder `Shopify-Filora-White/`, finish `walnut-black`)
| slug | AR | EN | type | image | purchasable (target, once priced) |
|---|---|---|---|---|---|
| filora-full-set | طقم فيلورا الكامل | Filora Complete Set | full-sets | `Kent-Filora-00-full-set.jpg` (+ `Shopify-Images/Shopify-filora.jpg`) | no · `is_full_set`, personalizable |
| filora-desk-pad | دسك باد فيلورا | Filora Desk Pad | desk-pads | `Kent-Filora-01-desk-pad.jpg` (+ `Shopify-filora-desk-pad.jpg` as mahogany) | no |
| filora-name-holder | حامل اسم فيلورا مع قلم | Filora Name Holder with Pen | nameplates | `Kent-Filora-02-name-holder.jpg` | no · personalizable |
| filora-file-holder | حامل ملفات فيلورا | Filora File Holder | trays-files | `Kent-Filora-03-file-holder.jpg` | no |
| filora-phone-holder | حامل موبايل فيلورا | Filora Phone Holder | accessories | `Kent-Filora-04-phone-holder.jpg` | **yes** · `[PRICE]` |
| filora-2-tier-tray | صينية أوراق فيلورا بدورين | Filora 2-Tier Document Tray | trays-files | `Kent-Filora-05-2-tier-tray.jpg` | no |
| filora-tissue-box | علبة مناديل فيلورا | Filora Tissue Box | boxes | `Kent-Filora-06-tissue-box.jpg` | **yes** · `[PRICE]` |
| filora-coaster-set | طقم كوستر فيلورا | Filora Coaster Set | accessories | `Kent-Filora-07-coaster-set.jpg` | **yes** · `[PRICE]` |
| filora-pen-cup | حامل أقلام فيلورا | Filora Pen Cup | pen-holders | `Kent-Filora-08-pen-cup.jpg` | **yes** · `[PRICE]` |
| filora-memo-holder | حامل ورق ملاحظات فيلورا | Filora Memo Holder | accessories | `Kent-Filora-09-memo-holder.jpg` | **yes** · `[PRICE]` |
| filora-letter-opener | فتاحة رسائل فيلورا | Filora Letter Opener | accessories | `Kent-Filora-10-letter-opener.jpg` | **yes** · `[PRICE]` |
| filora-card-box | علبة كروت فيلورا | Filora Card Box | boxes | `Kent-Filora-11-card-box.jpg` | **yes** · `[PRICE]` |

For the purchasable items, seed `show_price=True` with `price_egp` = `[PRICE]` left null. The admin must set a price before the item can actually be bought (the model validation in §10 enforces this, so seed them with `is_purchasable=False` and a TODO note listing these slugs).

**Leyenda** (folder `Shopify-Images/`, finish `mahogany-black`)
| slug | AR | EN | type | image |
|---|---|---|---|---|
| leyenda-14-piece-set | طقم ليندا ١٤ قطعة | Leyenda 14-Piece Set | full-sets | `Shopify-leyenda-14.jpg` (`is_full_set`, personalizable, piece_count 14) |
| leyenda-12-piece-set | طقم ليندا ١٢ قطعة | Leyenda 12-Piece Set | full-sets | `Shopify-leyenda-12.jpg` (`is_full_set`, piece_count 12) |
| leyenda-nameplate | لوحة اسم ليندا الذهبية | Leyenda Gold Nameplate | nameplates | `Shopify-leyenda-nameplate.jpg` (personalizable) |
| leyenda-crystal-pen-stand | حامل أقلام كريستال ليندا بساعة | Leyenda Crystal Pen Stand with Clock | pen-holders | `Shopify-leyenda-crystal-stand.jpg` (finish `black-gold`, personalizable) |

**Cardian**
| slug | AR | EN | type | image |
|---|---|---|---|---|
| cardian-pino-set | طقم كارديان بينو | Cardian Pino Set | full-sets | `Shopify-cardian-pino.jpg` (`is_full_set`, personalizable) |
| cardian-document-tray | صينية أوراق كارديان | Cardian Document Tray | trays-files | `Shopify-cardian-tray.jpg` |

**Lilac**
| slug | AR | EN | type | image |
|---|---|---|---|---|
| lilac-set | طقم ليلاك | Lilac Set | full-sets | `Shopify-lilac.jpg` (`is_full_set`, personalizable) |
| lilac-set-with-clock | طقم ليلاك بالساعة | Lilac Set with Clock | full-sets | `Shopify-lilac-clock.jpg` (`is_full_set`, personalizable) |

**Trust**
| slug | AR | EN | type | image |
|---|---|---|---|---|
| trust-set | طقم ترست | Trust Set | full-sets | `Shopify-trust.jpg` (`is_full_set`, personalizable) |

Mark `filora-full-set`, `leyenda-14-piece-set`, `cardian-pino-set`, `lilac-set-with-clock`, `trust-set`, and `leyenda-nameplate` as **featured** (Home grid, "All" tab).

Placeholder descriptions: write 2-3 formal sentences per product in both languages about materials (natural wood, genuine leather, gold-tone details), marked `[COPY REVIEW]` in the admin so the client can replace them.

---

## 17. Lifestyle Photography Slots

Managed through the `MediaSlot` model, so the client uploads real photos later without code changes. Until then, use a tasteful fallback: the product render on a dark radial stage (dark theme) or a warm linen-toned stage (light theme), plus a tiny admin-only "placeholder" badge.

| Key | Used on | Size (export) | Ratio | Shot direction |
|---|---|---|---|---|
| `HERO_MAIN` | Home hero | 2880×1620 (+ mobile 1080×1600) | 16:9 / 2:3 | A wide shot of a dark, wood-paneled executive office at dusk with warm practical lighting. The Leyenda 14-piece set on a large desk, the nameplate facing camera, slightly off-center to the end side so text fits on the start side. Shallow depth, no people. |
| `COLLECTIONS_HERO` | All Collections | 2880×1440 | 2:1 | Overhead flat lay of 2-3 sets on dark leather / stone. |
| `CRAFT_WOOD` | Home craft | 1200×1500 | 4:5 | Macro of the wood grain and a rounded edge, raking light. |
| `CRAFT_LEATHER` | Home craft | 1200×1500 | 4:5 | Macro of the desk-pad stitching. |
| `CRAFT_GOLD` | Home craft | 1200×1500 | 4:5 | Macro of the gold engraving on the nameplate, with a reflection. |
| `PERSONALIZATION_HERO` | Personalization | 2880×1440 | 2:1 | An artisan's hands finishing an engraved plate (hands only). |
| `CORPORATE_HERO` | Corporate | 2880×1440 | 2:1 | A formal ministerial office: flags out of focus (no identifiable emblem), the desk set in the foreground. |
| `CORPORATE_BOARDROOM` | Home corporate band | 1600×1200 | 4:3 | Boardroom table with matching sets at several seats. |
| `ABOUT_WORKSHOP` | About | 2880×1440 | 2:1 | Workshop interior with wood stock and tools, warm light. |
| `ABOUT_GALLERY_1…6` | About | 1200×1200 | 1:1 | Process details. |
| `OG_DEFAULT` | Social share fallback | 1200×630 | 1.91:1 | Wordmark + the Leyenda set on dark. |

Photo grading: warm, low-key, deep blacks, and highlights that never clip. The gold must read as gold, not yellow.

---

## 18. Arabic & English UI Copy

The tone is formal and dignified, in Modern Standard Arabic. Put these in `src/i18n/ar.json` and `en.json` (nested keys shown in dot notation).

| Key | AR | EN |
|---|---|---|
| nav.home | الرئيسية | Home |
| nav.collections | المجموعات | Collections |
| nav.products | المنتجات | Products |
| nav.personalization | التخصيص | Personalization |
| nav.corporate | الجهات والشركات | Corporate & Government |
| nav.about | عن كنت | About Kent |
| nav.contact | تواصل معنا | Contact |
| cta.requestQuote | اطلب عرض سعر | Request a Quote |
| cta.exploreCollections | استكشف المجموعات | Explore Collections |
| cta.corporateRequest | طلب مؤسسي | Corporate Request |
| cta.viewCollection | عرض المجموعة | View Collection |
| cta.viewAll | عرض كل المنتجات | View All Products |
| cta.addToCart | أضف إلى السلة | Add to Cart |
| cta.whatsapp | استفسر عبر واتساب | Ask on WhatsApp |
| cta.designNameplate | صمّم لوحتك | Design Your Nameplate |
| cta.submit | إرسال | Submit |
| cta.placeOrder | تأكيد الطلب | Place Order |
| hero.eyebrow | كنت فاين تاتش · منذ [FOUNDED_YEAR] | KENT FINE TOUCH · Since [FOUNDED_YEAR] |
| hero.title | الأناقة التي تليق بصاحب القرار | Elegance Worthy of the Decision-Maker |
| hero.subtitle | أطقم مكتب فاخرة من الخشب الطبيعي والجلد، تُصنع وتُخصَّص لمكاتب القيادات والجهات الرسمية. | Luxury desk sets in natural wood and leather, crafted and personalized for leaders' offices and official institutions. |
| essential.title | لا شيء سوى الجوهر، ودائمًا الاستثنائي | Only the Essential, Always the Exceptional |
| tabs.all | الكل | All |
| collections.title | المجموعات | The Collections |
| collections.pieces | {{count}} قطعة | {{count}} pieces |
| personalization.title | بصمتكم… محفورة بالذهب | Your Mark, Engraved in Gold |
| personalization.body | نحفر الأسماء والمناصب وشعارات الشركات والشعارات الرسمية بدقة متناهية، مع بروفة رقمية للاعتماد قبل التنفيذ. | We engrave names, titles, company logos and official emblems with exacting precision — with a digital proof for your approval before production. |
| personalization.line1 | السطر الأول | Line 1 |
| personalization.line2 | السطر الثاني | Line 2 |
| personalization.styleClassic | كلاسيكي | Classic |
| personalization.styleModern | عصري | Modern |
| personalization.uploadLogo | ارفع الشعار (اختياري) | Upload logo (optional) |
| personalization.proofNote | سيرسل فريق التصميم بروفة رقمية للاعتماد قبل التنفيذ. | Our design team will send a digital proof for approval before production. |
| craft.wood | خشب طبيعي منتقى | Selected Natural Wood |
| craft.leather | جلد فاخر بخياطة يدوية | Fine Hand-Stitched Leather |
| craft.gold | حفر ذهبي دقيق | Precision Gold Engraving |
| trust.line | نعتز بثقة جهات حكومية ومؤسسات كبرى في مصر والخليج — ونحترم خصوصيتها. | Trusted by government bodies and leading institutions across Egypt and the Gulf — and we honor their privacy. |
| corporate.title | تجهيز مكاتب القيادات والمؤسسات | Furnishing the Offices of Leaders and Institutions |
| corporate.bulk | طلبات بالكمية | Bulk Orders |
| corporate.fitout | تجهيز مكاتب كاملة | Complete Office Fit-Outs |
| corporate.emblem | أطقم بالشعار الرسمي | Official Emblem Sets |
| corporate.discretion | نتعامل مع كل طلب مؤسسي بسرية تامة، ولا نعرض أسماء عملائنا أو شعاراتهم دون إذن رسمي. | Every institutional order is handled in strict confidence. We never display client names or emblems without formal permission. |
| corporate.confidential | طلب سري | Confidential request |
| corporate.confidentialHelp | عند التفعيل، يطّلع على الطلب فريق الإدارة العليا فقط، ولن يُستخدم أي جزء منه في أعمالنا المعروضة. | When selected, only senior management will see this request, and no part of it will ever be used in our showcased work. |
| form.org | اسم الجهة / الشركة | Organization / Company |
| form.contactName | اسم المسؤول | Contact person |
| form.jobTitle | المسمى الوظيفي | Job title |
| form.phone | رقم الموبايل | Mobile number |
| form.email | البريد الإلكتروني | Email |
| form.country | الدولة | Country |
| form.city | المحافظة / المدينة | Governorate / City |
| form.offices | عدد المكاتب | Number of offices |
| form.collection | المجموعة المطلوبة | Preferred collection |
| form.notDecided | لم يُحدد بعد | Not decided yet |
| form.personalizationType | نوع التخصيص | Personalization type |
| form.optName | اسم | Name |
| form.optLogo | شعار الشركة | Company logo |
| form.optEmblem | شعار رسمي | Official emblem |
| form.optNone | بدون | None |
| form.date | الموعد المطلوب | Required date |
| form.notes | ملاحظات | Notes |
| form.consent | أوافق على سياسة الخصوصية | I agree to the Privacy Policy |
| form.required | هذا الحقل مطلوب | This field is required |
| form.invalidEmail | البريد الإلكتروني غير صحيح | Invalid email address |
| form.invalidPhone | رقم الموبايل غير صحيح | Invalid mobile number |
| form.fileTooLarge | حجم الملف يتجاوز ١٠ ميجابايت | File exceeds 10 MB |
| success.title | تم استلام طلبكم | Your request has been received |
| success.body | رقم الطلب {{ref}}. سيتواصل معكم أحد مستشارينا خلال يوم عمل واحد. | Reference {{ref}}. One of our advisors will contact you within one business day. |
| product.priceOnRequest | السعر عند الطلب | Price on request |
| product.finish | اللون والخامة | Finish |
| product.addPersonalization | أضف تخصيصًا | Add personalization |
| product.materials | الخامات | Materials |
| product.dimensions | المقاسات | Dimensions |
| product.care | العناية | Care |
| product.shipping | الشحن والتوصيل | Shipping & Delivery |
| product.related | يكتمل بها الطقم | Completes the Set |
| reassure.quality | ضمان الجودة | Quality Guaranteed |
| reassure.packaging | تغليف فاخر | Luxury Gift Packaging |
| reassure.discretion | سرية تامة | Full Discretion |
| cart.title | سلة المشتريات | Your Cart |
| cart.empty | السلة فارغة | Your cart is empty |
| cart.freeShippingLeft | أضف {{amount}} للحصول على شحن مجاني | Add {{amount}} for free shipping |
| cart.egyptOnly | الشراء المباشر متاح داخل مصر حاليًا — اطلب عرض سعر للتوصيل إلى الخليج. | Direct purchase is currently available within Egypt. Please request a quote for GCC delivery. |
| checkout.payOnline | الدفع الإلكتروني (بطاقات ومحافظ) | Pay online (cards & wallets) |
| checkout.cod | الدفع عند الاستلام | Cash on delivery |
| checkout.subtotal | المجموع الفرعي | Subtotal |
| checkout.shipping | الشحن | Shipping |
| checkout.total | الإجمالي | Total |
| checkout.paid | تم الدفع بنجاح. شكرًا لثقتكم. | Payment successful. Thank you for your trust. |
| checkout.failed | لم تكتمل عملية الدفع. يمكنكم المحاولة مرة أخرى. | Payment was not completed. Please try again. |
| contact.title | تواصل معنا | Get in Touch |
| footer.rights | جميع الحقوق محفوظة | All rights reserved |
| theme.dark | الوضع الداكن | Dark mode |
| theme.light | الوضع الفاتح | Light mode |
| cookie.text | نستخدم ملفات تعريف الارتباط لتحسين تجربتكم. | We use cookies to improve your experience. |
| cookie.accept | موافق | Accept |
| cookie.necessary | الضرورية فقط | Necessary only |
| notFound.title | الصفحة غير موجودة | Page not found |

---

## 19. Deployment (Hostinger VPS KVM 4)

**Server:** Hostinger VPS KVM 4 (4 vCPU, 16 GB RAM, 200 GB NVMe), with the Ubuntu 24.04 LTS template. The KVM 4 comfortably runs the whole stack and leaves headroom for Phase 2.

### 19.1 Initial server setup (document in README)
1. Create a non-root sudo user, SSH-key login only, and disable password auth. Set up UFW: allow 22, 80, 443.
2. Install Docker Engine + the Compose plugin. Enable unattended security upgrades.
3. Point DNS: `A [DOMAIN]` and `www` → the VPS IP. Add the Resend SPF/DKIM/DMARC records.
4. Clone the repo to `/srv/kent`, and create `.env` from `.env.example`.

### 19.2 `docker-compose.yml` services
| Service | Image | Notes |
|---|---|---|
| `db` | `postgres:16-alpine` | Volume `pgdata`. Not exposed publicly |
| `backend` | built from `backend/Dockerfile` | Gunicorn (`--workers 5`), runs `migrate` + `collectstatic` on start. Mounts `/srv/kent/media` |
| `worker` | same image | `python manage.py qcluster` (django-q2) |
| `frontend-build` | built from `frontend/Dockerfile` | One-shot: `npm ci && npm run build`, copies `dist/` to the shared volume `webroot`, and copies `dist/index.html` into the backend templates volume as `spa_shell.html` |
| `nginx` | `nginx:alpine` | Serves `webroot`, `/media/public`, and `/static`; proxies the rest to `backend`. Ports 80/443 |
| `certbot` | `certbot/certbot` | Let's Encrypt for `[DOMAIN]` + `www`, with a renewal loop |

### 19.3 Nginx routing (summary)
```
location /assets/        { root /webroot; expires 1y; add_header Cache-Control "public, immutable"; }
location /static/        { alias /srv/kent/static/; expires 30d; }
location /media/public/  { alias /srv/kent/media/public/; expires 30d; }
location /media/private/ { deny all; }
location /api/           { proxy_pass http://backend:8000; client_max_body_size 35m; }
location /[ADMIN_PATH]/  { proxy_pass http://backend:8000; }
location /               { proxy_pass http://backend:8000; }   # spa_shell with meta injection
```
Plus: redirect HTTP→HTTPS and `www`→apex, brotli/gzip, security headers (HSTS, X-Content-Type-Options, Referrer-Policy, and a CSP that allows GA4, Meta Pixel, Paymob, and the Maps embed).

### 19.4 Backups
- `scripts/backup_db.sh`: a nightly cron at 03:00 Cairo time that runs `pg_dump | gzip` to `/srv/kent/backups/db-YYYY-MM-DD.sql.gz`, deletes files older than 14 days, and rsyncs `/srv/kent/media` to `/srv/kent/backups/media/`.
- Turn on Hostinger's weekly VPS snapshot in hPanel.
- Recommended: periodically copy the backups off-server (document how; do not automate in Phase 1).

### 19.5 Deploy
`scripts/deploy.sh`: `git pull` → `docker compose build` → `docker compose run --rm frontend-build` → `docker compose up -d` → `docker compose exec backend python manage.py migrate` → a health check on `https://[DOMAIN]/api/settings/`.

---

*End of specification. Questions or ambiguities: ask the client before assuming.*
