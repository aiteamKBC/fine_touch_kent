"""
Demo shop for development: trial prices, stock, shipping fees, set-card titles and photos, the
pieces of the Leyenda set and sample orders, so buying, payment and the admin's sales pages can be
tried end to end. The values follow the approved designs (brand/reference-mockups/21–23).

    python manage.py seed_demo_shop          # apply (development only)
    python manage.py seed_demo_shop --clear  # put everything back exactly as it was

Every value it changes is saved first to PRIVATE_MEDIA_ROOT/demo-shop-backup.json; `--clear`
restores those values and deletes the sample orders. Prices are marked "[DEMO PRICE]" in the
products' internal notes.
"""

import json
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlencode

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Product, SetComponent
from apps.orders.models import (
    FulfillmentStatus,
    Order,
    PaymentStatus,
    ShippingZone,
)
from apps.orders.services import (
    create_order,
    make_token,
    mark_failed,
    mark_paid,
    release_stock,
)

MARK = "[DEMO PRICE]"
ORDER_MARK = "[DEMO ORDER]"
CARDS_DIR = Path(settings.BASE_DIR) / "seed" / "demo" / "cards"

# Set slug prefix → (card title, card photo in seed/demo/cards/, price, stock)
SETS = [
    ("leyenda-14", "Leyenda", "leyenda-14", "9000", 6),
    ("leyenda-12", "Leyenda 12", "leyenda-12", "8200", 3),
    ("filora", "Filora", "filora", "7800", 8),
    ("cardian", "Cardian Pino", "cardian-pino", "6500", 5),
    ("lilac-set-with-clock", "Lilac Clock", "lilac", "7600", 2),
    ("lilac", "Lilac", "lilac", "7200", 0),  # sold out, as in the home design
    ("trust", "Trust", "trust", "8400", 4),
]
# The newest set leads the home page ("New from Kent").
NEWEST_SET = "trust"
PIECE_PRICES = {
    "desk-pads": "2500",
    "trays-files": "2200",
    "nameplates": "1500",
    "pen-holders": "900",
    "accessories": "950",
    "boxes": "1200",
}
SPECIAL_PIECE_PRICES = {"crystal": "3200", "coaster": "400"}
# The Leyenda set's pieces in the set-detail design: (piece slug, qty, dimensions ar, en).
SET_COMPONENTS = {
    "leyenda-14-piece-set": [
        ("filora-desk-pad", 1, "60 × 40 سم", "60 × 40 cm"),
        ("leyenda-nameplate", 1, "25 × 8 × 25 سم", "25 × 8 × 25 cm"),
        ("filora-pen-cup", 1, "قطر 8 × ارتفاع 11 سم", "Ø 8 × H 11 cm"),
        ("cardian-document-tray", 1, "34 × 25 سم", "34 × 25 cm"),
        ("filora-card-box", 1, "20 × 12 × 20 سم", "20 × 12 × 20 cm"),
        ("filora-coaster-set", 2, "قطر 10 × سمك 0.8 سم", "Ø 10 × 0.8 cm"),
    ],
}
PIECE_STOCK = [12, 7, 0, 4, 15, 9, 2, 20, 6, 11, 3, 8, 14, 5]
ZONE_FEES = {"Cairo": "150", "Giza": "150", "Alexandria": "180"}
OTHER_ZONE_FEE = "120"

# (days ago, customer, governorate, method, [(slug prefix, qty)], payment, fulfillment)
ORDERS = [
    (0, "عميل تجريبي", "Cairo", "COD", [("leyenda-14", 1), ("filora-pen-cup", 1)], None, "NEW"),
    (1, "أحمد فؤاد", "Giza", "PAYMOB", [("filora-full", 1), ("filora-pen", 2)], "PAID", "SHIPPED"),
    (2, "سارة عادل", "Alexandria", "COD", [("filora-desk", 1)], None, "PROCESSING"),
    (3, "Omar Hassan", "Cairo", "PAYMOB", [("lilac-set-with-clock", 1)], "FAILED", "NEW"),
    (4, "شركة النور للاستشارات", "Dakahlia", "COD", [("trust", 1)], None, "DELIVERED"),
    (5, "هالة منصور", "Cairo", "PAYMOB", [("leyenda-name", 2)], "PAID", "DELIVERED"),
    (6, "كريم يوسف", "Giza", "COD", [("filora-card", 3)], None, "CANCELLED"),
]


def backup_path() -> Path:
    return Path(settings.PRIVATE_MEDIA_ROOT) / "demo-shop-backup.json"


def by_prefix(prefix: str, products):
    return next((p for p in products if p.slug.startswith(prefix)), None)


class Command(BaseCommand):
    help = "Development demo shop: trial prices, stock, fees, card photos and sample orders."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Undo everything it changed.")

    def handle(self, *args, clear, **options):
        if not settings.DEBUG:
            raise CommandError("The demo shop is for development only (DEBUG is off).")
        if clear:
            self.clear()
        else:
            self.apply()

    # ------------------------------------------------------------------ apply

    def apply(self):
        if backup_path().exists():
            raise CommandError("The demo shop is already applied. Run with --clear first.")
        backup = {"products": {}, "zones": {}, "card_files": [], "components": []}
        products = list(Product.objects.select_related("product_type").order_by("order", "id"))
        with transaction.atomic():
            sets = [p for p in products if p.is_full_set]
            pieces = [p for p in products if not p.is_full_set]
            for product in products:
                backup["products"][product.slug] = {
                    "price_egp": str(product.price_egp) if product.price_egp is not None else None,
                    "show_price": product.show_price,
                    "is_purchasable": product.is_purchasable,
                    "track_stock": product.track_stock,
                    "stock_quantity": product.stock_quantity,
                    "card_title": product.card_title,
                    "card_image": product.card_image.name,
                    "internal_notes": product.internal_notes,
                    "dimensions_ar": product.dimensions_ar,
                    "dimensions_en": product.dimensions_en,
                    "created_at": product.created_at.isoformat(),
                }
            for prefix, title, photo, price, stock in SETS:
                product = by_prefix(prefix, [p for p in sets if not p.card_title])
                if product is None:
                    continue
                product.card_title = title
                if not product.card_image and (CARDS_DIR / f"{photo}.webp").exists():
                    with open(CARDS_DIR / f"{photo}.webp", "rb") as fh:
                        product.card_image.save(f"{product.slug}.webp", File(fh), save=False)
                    backup["card_files"].append(product.card_image.name)
                self._price(product, price, stock)
            for i, product in enumerate(pieces):
                price = PIECE_PRICES.get(product.product_type.slug, "990")
                for word, special in SPECIAL_PIECE_PRICES.items():
                    if word in product.slug:
                        price = special
                self._price(product, price, PIECE_STOCK[i % len(PIECE_STOCK)])
            for product in sets:
                if product.price_egp is None:  # a set the table above does not know
                    self._price(product, "25000", 5)

            backup["components"] = self._components(products)
            newest = by_prefix(NEWEST_SET, sets)
            if newest is not None:
                Product.objects.filter(pk=newest.pk).update(created_at=timezone.now())

            for zone in ShippingZone.objects.all():
                backup["zones"][str(zone.pk)] = str(zone.fee_egp)
                zone.fee_egp = Decimal(ZONE_FEES.get(zone.governorate_en, OTHER_ZONE_FEE))
                zone.save(update_fields=["fee_egp", "updated_at"])

            created, first = self._orders()

        backup_path().parent.mkdir(parents=True, exist_ok=True)
        backup_path().write_text(json.dumps(backup, ensure_ascii=False, indent=1), "utf-8")
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo shop ready: {len(products)} products priced, "
                f"{len(backup['zones'])} shipping fees, {created} sample orders. "
                "Undo with: manage.py seed_demo_shop --clear"
            )
        )
        if first is not None:
            query = urlencode({"ref": first.reference, "token": make_token(first.reference)})
            site = settings.SITE_URL.rstrip("/")
            self.stdout.write(f"Order result page: {site}/ar/checkout/result?{query}")

    def _components(self, products) -> list[int]:
        """Adds the designed pieces to a set that has none yet; returns the new rows' ids."""
        by_slug = {p.slug: p for p in products}
        created = []
        for set_slug, lines in SET_COMPONENTS.items():
            the_set = by_slug.get(set_slug)
            if the_set is None or the_set.components.exists():
                continue
            for order, (slug, qty, dims_ar, dims_en) in enumerate(lines):
                piece = by_slug.get(slug)
                if piece is None:
                    continue
                if not piece.dimensions_ar and not piece.dimensions_en:
                    piece.dimensions_ar, piece.dimensions_en = dims_ar, dims_en
                    piece.save(update_fields=["dimensions_ar", "dimensions_en", "updated_at"])
                row = SetComponent.objects.create(
                    set=the_set,
                    piece=piece,
                    finish=piece.default_finish,
                    quantity=qty,
                    order=order,
                )
                created.append(row.pk)
        return created

    def _price(self, product, price, stock):
        product.price_egp = Decimal(price)
        product.show_price = True
        product.is_purchasable = True
        product.track_stock = True
        product.stock_quantity = stock
        if MARK not in product.internal_notes:
            product.internal_notes = f"{MARK}\n{product.internal_notes}".strip()
        product.save()

    def _orders(self) -> tuple[int, Order | None]:
        products = list(Product.objects.filter(is_active=True))
        zones = {z.governorate_en: z for z in ShippingZone.objects.filter(is_active=True)}
        count = 0
        first = None
        now = timezone.now()
        for days, name, governorate, method, lines, payment, fulfillment in ORDERS:
            items = []
            for prefix, qty in lines:
                product = by_prefix(prefix, products)
                if product is None or (product.track_stock and product.stock_quantity < qty):
                    continue
                items.append({"product": product, "finish": product.default_finish, "qty": qty})
            zone = zones.get(governorate) or next(iter(zones.values()), None)
            if not items or zone is None:
                continue
            order = create_order(
                {
                    "name": name,
                    "phone": f"0100000{count:04d}",
                    "email": f"demo{count + 1}@example.com",
                    "governorate": zone,
                    "city": "القاهرة" if governorate == "Cairo" else "—",
                    "address_line1": "عنوان تجريبي",
                    "items": items,
                    "payment_method": method,
                    "utm": {"source": "demo"},
                },
                "ar",
            )
            if payment == PaymentStatus.PAID:
                mark_paid(order, f"DEMO-{order.reference}")
            elif payment == PaymentStatus.FAILED:
                mark_failed(order, f"DEMO-{order.reference}")
            order.fulfillment_status = fulfillment
            order.internal_notes = ORDER_MARK
            order.save(update_fields=["fulfillment_status", "internal_notes", "updated_at"])
            if fulfillment == FulfillmentStatus.CANCELLED:
                release_stock(order)
            Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=days))
            for product in products:  # create_order changed stock in the database
                product.refresh_from_db(fields=["stock_quantity"])
            first = first or order
            count += 1
        return count, first

    # ------------------------------------------------------------------ clear

    def clear(self):
        path = backup_path()
        if not path.exists():
            raise CommandError("Nothing to undo: no demo shop backup found.")
        backup = json.loads(path.read_text("utf-8"))
        with transaction.atomic():
            deleted, _ = Order.objects.filter(
                internal_notes__startswith=ORDER_MARK, utm__source="demo"
            ).delete()
            SetComponent.objects.filter(pk__in=backup.get("components", [])).delete()
            for slug, values in backup["products"].items():
                product = Product.objects.filter(slug=slug).first()
                if product is None:
                    continue
                if product.card_image and product.card_image.name in backup["card_files"]:
                    product.card_image.delete(save=False)
                price = values["price_egp"]
                product.price_egp = Decimal(price) if price is not None else None
                for field in (
                    "show_price",
                    "is_purchasable",
                    "track_stock",
                    "stock_quantity",
                    "card_title",
                    "internal_notes",
                ):
                    setattr(product, field, values[field])
                product.card_image.name = values["card_image"] or ""
                if "dimensions_ar" in values:  # backups written before these were kept
                    product.dimensions_ar = values["dimensions_ar"]
                    product.dimensions_en = values["dimensions_en"]
                product.save()
                if values.get("created_at"):
                    Product.objects.filter(pk=product.pk).update(
                        created_at=datetime.fromisoformat(values["created_at"])
                    )
            for pk, fee in backup["zones"].items():
                ShippingZone.objects.filter(pk=pk).update(fee_egp=Decimal(fee))
        path.unlink()
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo shop removed: {deleted} demo records deleted, values restored."
            )
        )
