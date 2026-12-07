# Kent Fine Touch — بيانات الموقع لشات بوت واتساب

الملف ده بيشرح فين بيانات موقع اكسسوار المكاتب، وأسماء الجداول والأعمدة، والاستعلامات الجاهزة اللي البوت يقدر يستخدمها عشان يرد على العملاء.

---

## 1. البيانات متخزنة فين؟

| | |
|---|---|
| نوع قاعدة البيانات | PostgreSQL |
| المكان دلوقتي | **محلي على جهازك** (Docker)، **مش على Neon** |
| Host / Port | `127.0.0.1` / `5433` |
| اسم قاعدة البيانات | `kent` |
| الـ schema | `public` |
| اسم المستخدم وكلمة السر | في `backend/.env` (`DATABASE_URL`). متحطهمش في البوت ولا تبعتهم لحد |

> مشروع Neon الموجود على حسابك (`pcp`) بتاع مشروع تاني (Evidrise / learn_hub) ومفيهوش أي جدول من دول.
>
> **مهم:** البوت لو شغال على سيرفر أونلاين مش هيقدر يوصل لقاعدة بيانات على جهازك (`127.0.0.1`). لازم يتربط بقاعدة بيانات الموقع بعد ما يترفع (production)، أو بالـ API بتاع الموقع (جزء 4).

---

## 2. الجداول اللي البوت محتاجها

كل نص ليه نسختين: `_ar` عربي و `_en` إنجليزي (مثلاً `name_ar` و `name_en`). العمود اللي من غير لاحقة هو نفس العربي.

### `catalog_product` — المنتجات (الأطقم والقطع)
| العمود | المعنى |
|---|---|
| `id`, `slug` | المعرّف، والـ slug بيتحط في الرابط: `/ar/products/<slug>` |
| `code` | كود المنتج |
| `name_ar`, `name_en` | الاسم |
| `card_title` | الاسم اللاتيني على الكارت (مثلاً *Leyenda*) |
| `subtitle_ar`, `short_description_ar`, `description_ar` | الوصف |
| `materials_ar`, `dimensions_ar`, `care_ar` | الخامات، المقاسات (نص)، طريقة العناية |
| `length_cm`, `width_cm`, `height_cm`, `diameter_cm`, `shape` | المقاسات بالأرقام والشكل (`rectangle/square/round/oval`) |
| `price_egp` | السعر بالجنيه |
| `show_price` | لو `false`، السعر **عند الطلب** ومينفعش البوت يقوله |
| `is_purchasable` | ينفع يتشترى أونلاين ولا بعرض سعر بس |
| `is_personalizable` | ينفع يتحفر عليه اسم |
| `track_stock`, `stock_quantity` | المخزون: لو `track_stock = true` و `stock_quantity = 0` يبقى **نفد** |
| `is_full_set`, `piece_count` | طقم كامل وعدد قطعه |
| `collection_id` → `catalog_collection` | المجموعة |
| `product_type_id` → `catalog_producttype` | نوع القطعة |
| `default_finish_id` → `catalog_finish` | التشطيب الافتراضي |
| `is_active` | **اعرض بس `is_active = true`** |
| `internal_notes` | ملاحظات داخلية، **ممنوع يظهر للعميل** |

### `catalog_product_finishes` — التشطيبات المتاحة لكل منتج
`product_id` → `catalog_product`، `finish_id` → `catalog_finish`

### `catalog_finish` — التشطيبات (الألوان)
`slug`, `name_ar`, `name_en`, `swatch_hex`, `order`

### `catalog_collection` — المجموعات (Leyenda، Filora، …)
`slug`, `name_ar`, `name_en`, `descriptor_ar` (جملة وصف قصيرة), `story_ar` (قصة المجموعة), `is_active`, `is_featured`, `order`

### `catalog_producttype` — أنواع القطع
`slug`, `name_ar`, `name_en`، مثلاً: أطقم كاملة، حامل أقلام، دسك باد، لوحة اسم…

### `catalog_setcomponent` — قطع كل طقم
| العمود | المعنى |
|---|---|
| `set_id` → `catalog_product` | الطقم |
| `piece_id` → `catalog_product` | القطعة جوه الطقم |
| `finish_id` → `catalog_finish` | تشطيب القطعة في الطقم |
| `quantity` | العدد |
| `order` | الترتيب |

### `core_sitesettings` — بيانات الشركة (صف واحد بس)
| العمود | المعنى |
|---|---|
| `company_name_ar` | اسم الشركة |
| `phone`, `whatsapp`, `public_email`, `sales_email` | التواصل |
| `address_ar`, `hours_ar` | العنوان ومواعيد العمل |
| `facebook_url`, `instagram_url`, `linkedin_url` | السوشيال |
| `free_shipping_threshold` | الشحن مجاني لو الطلب من المبلغ ده أو أكتر. **لو `0` أو فاضي يبقى مفيش شحن مجاني** |
| `personalization_fee_egp` | رسوم حفر الاسم (لو فاضي يبقى الحفر بعرض سعر بس) |
| `cancel_free_hours` | عدد الساعات اللي العميل يقدر يلغي فيها مجاناً بعد الطلب (الافتراضي 48) |
| `cancel_fee_percent` | نسبة رسوم الإلغاء بعد المدة المجانية (الافتراضي 10%) |

### `orders_shippingzone` — الشحن حسب المحافظة
`governorate_ar`, `governorate_en`, `fee_egp`, `is_active`

### `core_page` — الصفحات النصية
`slug` (`about`, `privacy`, `shipping-returns`, `terms`), `title_ar`, `body_ar`، وفيها سياسة الشحن والاسترجاع والشروط.

### `orders_order` و `orders_orderitem` — الطلبات (للمتابعة بس)
| العمود | المعنى |
|---|---|
| `reference` | رقم الطلب (مثلاً `KO-2026-000001`) |
| `phone` | موبايل العميل، **استخدمه للتحقق** |
| `fulfillment_status` | `NEW` جديد · `PROCESSING` قيد التجهيز · `SHIPPED` تم الشحن · `DELIVERED` تم التوصيل · `CANCELLED` ملغي |
| `payment_status` | `PENDING` في انتظار الدفع · `PAID` مدفوع · `FAILED` فشل · `REFUNDED` مسترد |
| `payment_method` | `PAYMOB` أونلاين · `COD` الدفع عند الاستلام |
| `total`, `shipping_fee`, `created_at` | الإجمالي والشحن والتاريخ |
| `cancelled_at` | وقت إلغاء العميل للطلب (فاضي لو مش ملغي) |
| `cancel_fee` | رسوم الإلغاء = الإجمالي × `cancel_fee_percent`، بس للطلبات المدفوعة أونلاين اللي اتلغت بعد المدة المجانية. غير كده `0` |
| `refunded_at` | وقت ما الإدارة أكدت رد المبلغ (فاضي لو لسه) |

**الإلغاء والاسترداد:**
- العميل يقدر يلغي بس لو الطلب لسه `NEW` أو `PROCESSING`. بعد الشحن مينفعش.
- طلب ملغي ومدفوع (`CANCELLED` + `PAID`) يبقى **ليه فلوس مستحقة**: المبلغ = `total - cancel_fee`.
- بعد ما الإدارة تأكد الرد، `payment_status` يبقى `REFUNDED` و `refunded_at` يتملى.

`orders_orderitem`: `order_id`, `product_id`, `finish_id`, `qty`, `unit_price`, `personalization` (JSON فيه `line1` / `line2`)

### جداول ممنوع البوت يقرا منها
`auth_user` · `leads_quoterequest` · `leads_contactmessage` · `leads_quoteattachment` · عمود `internal_notes` في أي جدول · أعمدة `paymob_*` · `utm`. دي بيانات عملاء تانيين أو بيانات داخلية.

---

## 3. استعلامات جاهزة (قراءة بس)

**كل الأطقم المتاحة بأسعارها:**
```sql
SELECT p.slug, p.card_title, p.name_ar, c.name_ar AS collection, p.piece_count,
       CASE WHEN p.show_price THEN p.price_egp END AS price_egp,
       NOT (p.track_stock AND p.stock_quantity = 0) AS in_stock
FROM catalog_product p
JOIN catalog_collection c ON c.id = p.collection_id
WHERE p.is_active AND c.is_active AND p.is_full_set
ORDER BY c."order", p."order";
```

**البحث عن منتج بالاسم:**
```sql
SELECT p.slug, p.name_ar, p.card_title, p.price_egp, p.show_price, p.dimensions_ar, p.materials_ar
FROM catalog_product p
JOIN catalog_collection c ON c.id = p.collection_id
WHERE p.is_active
  AND (p.name_ar ILIKE '%' || :q || '%' OR p.name_en ILIKE '%' || :q || '%'
       OR c.name_ar ILIKE '%' || :q || '%' OR c.name_en ILIKE '%' || :q || '%');
```

**التشطيبات المتاحة لمنتج:**
```sql
SELECT f.name_ar, f.name_en
FROM catalog_product_finishes pf
JOIN catalog_finish f ON f.id = pf.finish_id
JOIN catalog_product p ON p.id = pf.product_id
WHERE p.slug = :slug
ORDER BY f."order";
```

**قطع طقم معيّن:**
```sql
SELECT piece.name_ar, sc.quantity, piece.dimensions_ar, f.name_ar AS finish
FROM catalog_setcomponent sc
JOIN catalog_product s     ON s.id = sc.set_id
JOIN catalog_product piece ON piece.id = sc.piece_id
LEFT JOIN catalog_finish f ON f.id = sc.finish_id
WHERE s.slug = :set_slug
ORDER BY sc."order";
```

**الشحن لمحافظة + حد الشحن المجاني:**
```sql
SELECT z.governorate_ar, z.fee_egp, s.free_shipping_threshold
FROM orders_shippingzone z, core_sitesettings s
WHERE z.is_active AND z.governorate_ar ILIKE '%' || :gov || '%';
```

**بيانات التواصل والمواعيد:**
```sql
SELECT company_name_ar, phone, whatsapp, public_email, address_ar, hours_ar, personalization_fee_egp
FROM core_sitesettings LIMIT 1;
```

**سياسة الإلغاء:**
```sql
SELECT cancel_free_hours, cancel_fee_percent FROM core_sitesettings LIMIT 1;
```

**متابعة طلب (لازم رقم الطلب والموبايل الاتنين):**
```sql
SELECT reference, fulfillment_status, payment_status, payment_method, total, created_at,
       cancelled_at, cancel_fee, refunded_at
FROM orders_order
WHERE reference = :reference AND phone = :phone_from_whatsapp;
```
> البوت ميعرضش أي طلب إلا لو رقم الطلب ورقم الموبايل اللي بيكلم منه الاتنين مطابقين.

---

## 4. البديل الأأمن: الـ API بتاع الموقع (من غير ما تفتح قاعدة البيانات)

كل الروابط دي عامة وللقراءة بس، وبترجع JSON. ضيف `?lang=ar` أو `?lang=en` لأي رابط.

| الرابط | بيرجع إيه |
|---|---|
| `GET /api/settings/` | بيانات الشركة والتواصل والشحن المجاني ورسوم الحفر، وسياسة الإلغاء في `site.cancellation` (`free_hours`, `fee_percent`) |
| `GET /api/collections/` و `/api/collections/<slug>/` | المجموعات |
| `GET /api/products/` | المنتجات. فلاتر: `q=` بحث، `type=`، `collection=`، `finish=`، `page_size=` |
| `GET /api/products/<slug>/` | تفاصيل منتج كاملة، ولو طقم بترجع قطعه |
| `GET /api/product-types/` | أنواع القطع |
| `GET /api/finishes/` | التشطيبات |
| `GET /api/shipping-zones/` | المحافظات ورسوم الشحن |
| `GET /api/pages/<slug>/` | `about`، `shipping-returns`، `terms`، `privacy` |

> متابعة الطلب من الـ API (`/api/orders/<ref>/status/`) محتاجة توكن سري بيتبعت للعميل بعد الشراء، فالبوت مش هيقدر يستخدمها، وكذلك إلغاء الطلب (`POST /api/orders/<ref>/cancel/`) محتاج نفس التوكن، فالبوت يوجّه العميل للرابط اللي في إيميل الطلب. للمتابعة استخدم الاستعلام اللي في جزء 3 بمستخدم قراءة بس.

**توصية:** خلي البوت يكلم قاعدة البيانات بمستخدم PostgreSQL صلاحياته **SELECT بس** على الجداول اللي في جزء 2، أو خليه يستخدم الـ API.
