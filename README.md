# Kent Fine Touch — Website

Bilingual (Arabic RTL default + English) luxury catalog for Kent Fine Touch executive desk sets,
with quote requests, a corporate/government path, nameplate personalization and Egypt-only checkout.

The single source of truth is [KENT_FINE_TOUCH_WEBSITE_SPEC.md](KENT_FINE_TOUCH_WEBSITE_SPEC.md).

| Part | Stack |
|---|---|
| `frontend/` | React 18 · TypeScript · Vite · Tailwind v3 · React Router v6 · TanStack Query · i18next · Zustand |
| `backend/` | Python 3.12 · Django 5.2 · DRF · django-unfold · modeltranslation · django-q2 · anymail (Resend) |
| Database | PostgreSQL 16 (Docker) |

## Build status

| Phase | Scope | Status |
|---|---|---|
| 0 | Scaffolding | ✅ done |
| 1 | Design system & shell | ◐ built with Phase 3 — `/ar/_styleguide` page still to do |
| 2 | Catalog backend + seed | ✅ done |
| 3 | Public catalog pages, QuoteModal, emails | ✅ done |
| 4 | Personalization | ✅ built from the approved designs (live nameplate preview, snapshot attached to the request) |
| 5 | Corporate path & content pages | ✅ corporate and about built from the designs; contact form (`POST /api/contact/`) |
| 6 | Cart, checkout, Paymob, COD | ✅ cart, guest checkout, COD; Paymob ready once its keys are in `backend/.env` |
| 7 | SEO, analytics, polish | — |
| 8 | Deployment (Hostinger VPS) | — |

## Search metadata and launch settings

SEO metadata is resolved in `backend/apps/core/seo.py` and shared by the initial
Django HTML response and React navigation through `/api/seo/?path=/ar/...`.
It includes Arabic/English titles and descriptions, canonical URLs, reciprocal
hreflang links, Open Graph/Twitter tags, and Product/Organization/WebSite/Breadcrumb
structured data. Product prices are emitted only when publicly shown and purchasable;
stock uses actual inventory. No reviews or ratings are fabricated.

`/sitemap.xml` lists public pages and active products/collections in both languages.
Cart, checkout, result pages, unfinished legal pages and search/filter variants are
noindex. Missing/inactive detail pages return HTTP 404 from the storefront view.
The SEO fields in the admin override the relevant language's defaults.

Until a domain is purchased, keep `SEO_INDEXABLE=False`. This emits noindex metadata
and a disallow-all robots.txt. To launch:

1. Set `SITE_URL=https://your-domain` and configure the same host for Django and HTTPS.
2. Run `npm run build` in `frontend`; set `FRONTEND_DIST` to the directory holding its
   `index.html`. In containers mount the frontend `/webroot` volume into Django at
   the configured path. Production Compose/Nginx hosting is still a separate setup.
3. Serve `/assets/`, `/images/`, `/placeholders/`, the favicon files, and public media
   as static files. Forward `/ar`, `/en`, and their child paths, `/robots.txt`, and
   `/sitemap.xml` to Django. **Do not use an index.html-only SPA fallback** for public
   pages: it bypasses the server metadata and real 404 responses.
4. Upload the default social sharing image under Site settings (recommended 1200×630).
5. Once the public HTTPS deployment is ready, set `SEO_INDEXABLE=True` and restart
   Django. Verify the initial HTML, canonical host, robots.txt and sitemap.xml.
6. Verify domain ownership in Google Search Console, submit `/sitemap.xml`, and use
   URL Inspection and the Rich Results Test on live product URLs.

The server renders metadata, not the full React page content; the storefront body
still renders with JavaScript. Vite development serves client metadata and proxies
robots/sitemap to the backend. No public deployment, Google verification or indexing
is performed by these code changes.

Validation: `python manage.py test apps.core.test_seo` and `npm run build`.

## Prerequisites

- Docker (for the dev database)
- Python 3.12
- Node.js 24 (the version used by the frontend Docker image and local checks)

## Local development

### 1. Database

```sh
docker compose -f docker-compose.dev.yml up -d
```

Postgres listens on **host port 5433**, so it doesn't clash with a local Postgres on 5432.
To change the port, set `KENT_DEV_DB_PORT` and update `DATABASE_URL` in `backend/.env`.

### 2. Backend (Django)

```sh
cd backend
python -m venv .venv                 # Windows: py -3.12 -m venv .venv
.venv/Scripts/activate               # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                 # then set DJANGO_SECRET_KEY
python manage.py migrate             # also creates the Admin and Sales groups
python manage.py seed_site           # site settings (from SITE_* in .env), stats, media slots, pages
python manage.py seed_catalog        # types, finishes, 5 collections, 21 products + images
python manage.py createsuperuser
python manage.py runserver           # http://127.0.0.1:8000
```

For local development, an inherited shell variable such as `DEBUG=release` overrides
`DEBUG=True` in `backend/.env` and prevents Django from serving product images.
If image files exist but `/media/public/` returns 404, set `$env:DEBUG = 'True'`
in the PowerShell terminal before starting `runserver`. This is a local development
setting; production keeps debug disabled and serves media through Nginx.

- Admin: `http://127.0.0.1:8000/<ADMIN_PATH>/` (`admin` in development; a non-default path in production).
- Health check: `http://127.0.0.1:8000/api/health/`
- Emails print to the console until `RESEND_API_KEY` is set.
- django-q2 tasks run inline in development (`Q_SYNC=True`). To test the real worker, set
  `Q_SYNC=False` and run `python manage.py qcluster` in another terminal.

### 3. Frontend (Vite)

```sh
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

Vite proxies `/api` and `/media/public` to Django. If Django or Vite use other ports, copy
`frontend/.env.example` to `frontend/.env.local` and set `VITE_API_PROXY_TARGET` / `VITE_PORT`.

Open `http://localhost:5173/` → it redirects to `/ar` (or `/en` for English browsers). In Phase 0 the
page shows **API status: OK · db up** when the whole chain works.

### Seed data

Unzip `Kent-Shopify-Images.zip` into `backend/seed/images/` (keep its two folders,
`Shopify-Images/` and `Shopify-Filora-White/`), then run `seed_site` and `seed_catalog`.

- Both commands are safe to re-run: they create what is missing and fill empty fields only,
  so edits made in the admin are kept. `--force` resets the seeded fields to the seed values.
- Product descriptions are placeholders: each product's internal notes say `[COPY REVIEW]`;
  filter **Pieces → copy review** in the admin to find them.
- Seven Filora items are purchasable targets (spec §16.4). They are seeded with `show_price` on and
  no price; set a price in the admin, then turn on **purchasable**. `seed_catalog` prints the list.
- Bracketed `SITE_*` placeholders are skipped for fields that must validate (emails, WhatsApp,
  founded year, URLs) and kept for free-text fields (phone, address, hours) as visible reminders.
- WebP renditions (480 / 960 / 1600 / 2400 px) are generated by a django-q2 task after each image
  is saved. Regenerate everything with `python manage.py generateimages`.
- `python manage.py seed_shipping_zones` creates Egypt's 27 governorates (Arabic + English) as
  shipping zones. New zones get the placeholder fee `SHIPPING_FEE` from `backend/.env`
  (spec §1 `[SHIPPING_FEE]`, default 0); set the real fees in **Orders → Shipping zones**. Re-running
  keeps fees edited in the admin; `--force` resets names, order and fees to the seed values.
- To test checkout manually, open a product in the admin, set a price, turn on **show price**, then
  **purchasable** (the admin refuses purchasable without a visible price).

### Quote requests and email

`POST /api/quotes/` (the site-wide **Request a Quote** form) saves a `KQ-YYYY-NNNNNN` request with
status NEW and sends two emails through django-q2: a confirmation to the customer (in their language)
and a notification to the sales team (Arabic by default, `SALES_EMAIL_LANGUAGE`).

- Without `RESEND_API_KEY` the emails are printed in the Django console.
- The sales email goes to **Site settings → sales email**, or to `SALES_EMAIL` in `backend/.env`
  while that is empty. With neither set, only the customer email is sent (a warning is logged).
- Every public form is limited to 5 posts per minute per IP, has a hidden honeypot field and refuses
  posts from other sites (Origin check). If you run Vite on a port other than 5173, add that origin to
  `CORS_ALLOWED_ORIGINS` in `backend/.env`, or quote submissions are refused with 403.

### Admin roles (spec §10.2)

`migrate` keeps two groups in sync (or run `python manage.py setup_roles`):

- **Admin** — every permission.
- **Sales** — view/change on leads and orders only; on a lead they can change status, internal
  notes and assignee, and export CSV. No Catalog, Content, Settings or Users, no delete.

Add staff users to a group and tick **Staff status** so they can log in.

### Admin layout (approved admin designs 21–24)

The admin is django-unfold with a Kent skin: `backend/static/admin/kent/kent-admin.css`
(IBM Plex Sans Arabic, the beige/walnut palette, light and dark), colours in `UNFOLD["COLORS"]`,
and the sidebar and tabs in `UNFOLD_NAVIGATION` / `UNFOLD_TABS` (`config/settings/base.py`).

- **Overview** (`templates/admin/index.html`, data from `apps/core/dashboard.py`): new quote and
  corporate requests, today's orders, uncollected cash on delivery, the latest requests, and
  to-dos that link to **Pieces** filtered by what is missing (photos, measurements, English).
  Each user only sees the cards their permissions allow.
- The header (`templates/admin/base_site.html`) adds search (Unfold's command palette),
  light/dark, a bell for new requests and **Preview site** (`SITE_URL`).
- **Sets** and **Pieces** are two lists over the same products (proxy models `DeskSet` / `Piece`,
  split by **full set**). Drag the rows of **Sets** to set the order used by `/sets` and the
  home page (`sort=position` in the API). Each set has a **Set components** tab: pick pieces,
  their finish and quantity; saving the set updates its piece count. A piece shows the sets that
  use it. **Save as draft** hides a product; the row menu publishes or hides it.
- Pieces have a product code and structured measurements (shape, length, width, diameter,
  height). When the free-text dimensions are empty the site shows the measurements instead.

Unfold has no fieldset tabs inside an inline-tabbed form, so on the edit pages the fields are
grouped in cards on the **Basic data** tab, and components and images are tabs of their own.

### Admin translations

The admin is in Arabic (`backend/locale/ar/LC_MESSAGES/django.po`, compiled `.mo` committed).
GNU gettext is not needed: `scripts/i18n.py` uses polib (in `requirements-dev.txt`).

```sh
cd backend
python scripts/i18n.py extract   # add new strings from apps/, config/, templates/ and Unfold
# translate the empty msgstr entries in the .po
python scripts/i18n.py check     # fails while a string has no Arabic
python scripts/i18n.py compile   # writes django.mo; commit both files
```

django-unfold ships no translations, so `extract` also collects the Unfold strings that Django's
own Arabic catalogs do not cover.

### Public API (spec §11)

All read endpoints take `?lang=ar|en` (default `ar`), return already-localized fields and send
`Cache-Control: public, max-age=300`.

| Endpoint | Returns |
|---|---|
| `GET /api/settings/` | Public site settings, trust stats, media slots (`null` = not uploaded yet) |
| `GET /api/collections/` · `/api/collections/<slug>/` | Collections; detail adds types present, finishes, products, full set |
| `GET /api/product-types/` · `/api/finishes/` | Tabs and finish swatches |
| `GET /api/products/?type=&collection=&featured=&page=` | Product tiles, 12 per page |
| `GET /api/products/<slug>/` | Detail with images grouped by finish and related products |
| `GET /api/pages/<slug>/` | `about`, `privacy`, `shipping-returns`, `terms` |

Prices appear only when a product's **show price** is on; `sales_email` and secrets are never exposed.

### Brand assets

The client's logo originals live in `brand/source/`. On the site the logo's orange accent (bird and
"Fine Touch") is shown in the site's gold — a client decision. The web versions are generated from
the originals:

```sh
backend/.venv/Scripts/python scripts/build_brand_assets.py
```

This writes the logo for the dark theme (white + gold) and the light theme (black + gold), cropped and
on transparency, to `frontend/src/assets/brand/` and `backend/static/brand/` (emails, admin), plus
the gold bird favicons in `frontend/public/`. Re-run it whenever the originals change.

## Quality checks

```sh
# backend
ruff check . && black --check .
python manage.py check
python manage.py test
python scripts/i18n.py check
DJANGO_SETTINGS_MODULE=config.settings.prod python manage.py check --deploy

# frontend
npm run lint
npm run typecheck
npm run format:check
npm run build
node --test tests/*.test.mjs
```

### Continuous checks while developing

From the repository root, run the watcher using a Python environment with
`backend/requirements-dev.txt` installed (the local QA environment is shown below):

```sh
.qa-venv/Scripts/python.exe scripts/watch_qa.py
```

It waits for six seconds without source changes, then reruns checks for the changed
backend or frontend. Results are saved in `.qa/latest.json` and `.qa/watch.log`.
Press Ctrl+C to stop; add `--once` for a single pass. It does not edit application files.
Backend watcher tests use an isolated in-memory SQLite database; PostgreSQL integration
checks should also be run separately against the development database.

## Configuration

### Reference-design pages

The pages follow the client's approved mockups, kept in `brand/reference-mockups/`
(3–18.png: home, collections, products, personalization, corporate, about, cart and order result,
each in light and dark; 19–20.png: the desk-sets page `/sets` and the current home). English
equivalents live under `/en`.

- `/sets` lists the products of type **Full Sets**. Each card shows the collection's English name
  and the product's **card subtitle** (Arabic and English tabs of the product in the admin; the
  product name is shown while it is empty). Card images are the product's primary image on a
  warm backdrop drawn in CSS.

- Colours are tokens in `frontend/src/styles/tokens.css` (one block per theme); page styles are in
  `frontend/src/styles/site.css`, which loads last and overrides the older `royal.css`.
- Lifestyle photos (hero, about, corporate, materials, nameplate, order result) are temporary crops
  of the mockups, generated by `backend/.venv/Scripts/python scripts/crop_reference_images.py`
  into `frontend/public/images/ref/`. Upload real photos in **Media slots** in the admin: a filled
  slot replaces the crop. Product and collection images always come from the catalog.
- Cart (`/cart`), checkout (`/checkout`) and the order result (`/checkout/result`) use
  `POST /api/orders/` and `GET /api/orders/<ref>/status/?token=`. The cart is kept in the browser
  (`kent-cart` in localStorage); the server recalculates every price and fee.

Personalization and corporate forms submit to the existing `POST /api/quotes/`
endpoint with `request_kind`, structured `request_details` and `privacy_consent`.
Uploads use multipart form data with repeated `files` fields (up to three files,
10 MB each); JSON fields are JSON-encoded in multipart requests. Install the updated
backend requirements and run migrations before starting the server.

Uploaded artwork is stored privately and downloaded through the authenticated
`/api/request-files/<id>/` endpoint. Confidential requests are visible only to Admin
users and are excluded from sales notifications. The nameplate preview illustrates
text and finish selection; uploaded logos are reviewed separately for final artwork.

| File | Purpose |
|---|---|
| `backend/.env` (from `.env.example`) | Local Django settings, secrets, and the §1 SiteSettings seed values |
| `frontend/.env.local` (from `.env.example`) | Dev proxy target and port |
| `.env` at the root (from `.env.example`) | Production stack on the VPS (Phase 8) |

Secrets (Resend, Paymob, DB password, Django secret key) go in `.env` files only and are never committed.
Business values (phone, WhatsApp, address, stats…) are edited in the admin's **Site Settings** once
Phase 2 is built; the `.env` values only seed them.

### Paymob checkout

The backend creates an Intention and redirects the customer to Paymob Unified
Checkout. Card details stay on Paymob. Only a verified server webhook can confirm
payment; the browser return URL never marks an order paid.

Flow: cart → server-priced order → payment attempt → Paymob checkout → signed
webhook → order status → customer result page and order notification.

| File | Responsibility |
|---|---|
| `backend/apps/orders/models.py` | Orders and separate payment attempts |
| `backend/apps/orders/paymob.py` | Intention API, checkout URL, HMAC verification |
| `backend/apps/orders/views.py` | Create, retry, status and webhook endpoints |
| `backend/apps/orders/services.py` | Prices, inventory and payment transitions |
| `backend/apps/orders/admin.py` | Read-only payment attempt history on orders |
| `frontend/src/pages/CheckoutPage.tsx` | Submit an order and open hosted checkout |
| `frontend/src/pages/OrderResultPage.tsx` | Poll backend status and resume/retry payment |

Endpoints: `POST /api/orders/`, `GET /api/orders/<reference>/status/?token=...`,
`POST /api/orders/<reference>/retry-payment/`, and
`POST /api/payments/paymob/webhook/`. Customer status/retry require the signed
order access token. Webhooks require the Paymob HMAC, signed provider order ID,
expected integration, exact amount and currency. Repeated callbacks do not
repeat order-paid notifications. Old failed attempts cannot fail a newer attempt.

Attempts progress through `creating`, `ready`, `paid` or `failed`. A timeout can
leave an attempt `unknown`; inconsistent payment data is flagged `review`.
These cases block a new payment until reconciled with Paymob to avoid charging
twice. An unexpired ready checkout is reused. The private checkout URL is not
shown in the admin attempt history. Refund/void and authorization-only callbacks
do not count as a completed sale; issuing refunds or captures is not implemented.

Before enabling payment, configure `PAYMOB_SECRET_KEY`, `PAYMOB_PUBLIC_KEY`,
`PAYMOB_HMAC_SECRET` and `PAYMOB_INTEGRATION_IDS` in `backend/.env`. Test/live
keys and integration IDs must belong to the same environment. Set `SITE_URL`
and `BACKEND_URL` to the public HTTPS frontend/backend addresses, or override
the webhook address with `PAYMOB_NOTIFICATION_URL`.

From `backend/`, run `python manage.py migrate` and `python manage.py check_paymob`.
The latter validates configuration locally without showing keys or making a
payment. Then verify sandbox success, decline, cancellation, retry, delayed
webhook and duplicate webhook using the real Paymob test account before going
live. Automated tests mock Paymob and do not establish live connectivity.
Without credentials and a public callback URL, real payment remains inactive.

## Repository layout

```
backend/   config/ (settings base|dev|prod, urls) · apps/{core,catalog,leads,orders,notifications}
           templates/ · seed/images/
frontend/  src/{app,pages,components,i18n,lib,stores,styles} · public/placeholders/
nginx/     kent.conf (Phase 8)
scripts/   backup_db.sh, deploy.sh (Phase 8)
```

## Deployment

Hostinger VPS KVM 4 with Docker Compose. The production compose file, Nginx config, SSL,
backups and the deploy script are written in Phase 8 (spec §19).
