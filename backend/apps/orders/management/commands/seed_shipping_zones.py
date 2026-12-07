"""
python manage.py seed_shipping_zones [--force]

Creates Egypt's 27 governorates as shipping zones (spec §14 Phase 6). New zones get the
placeholder fee from ``SHIPPING_FEE`` in backend/.env (spec §1 ``[SHIPPING_FEE]``, default 0);
set the real fees in the admin (Orders → Shipping zones).

Safe to re-run: existing zones (matched by Arabic or English name) are left alone, so fees
edited in the admin are kept. ``--force`` resets names, order and fee to the seed values.
"""

from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from apps.orders.models import ShippingZone

# (Arabic, English), in the order shown in the checkout select.
GOVERNORATES = [
    ("القاهرة", "Cairo"),
    ("الجيزة", "Giza"),
    ("الإسكندرية", "Alexandria"),
    ("القليوبية", "Qalyubia"),
    ("الدقهلية", "Dakahlia"),
    ("الشرقية", "Sharqia"),
    ("الغربية", "Gharbia"),
    ("المنوفية", "Monufia"),
    ("البحيرة", "Beheira"),
    ("كفر الشيخ", "Kafr El Sheikh"),
    ("دمياط", "Damietta"),
    ("بورسعيد", "Port Said"),
    ("الإسماعيلية", "Ismailia"),
    ("السويس", "Suez"),
    ("الفيوم", "Faiyum"),
    ("بني سويف", "Beni Suef"),
    ("المنيا", "Minya"),
    ("أسيوط", "Asyut"),
    ("سوهاج", "Sohag"),
    ("قنا", "Qena"),
    ("الأقصر", "Luxor"),
    ("أسوان", "Aswan"),
    ("البحر الأحمر", "Red Sea"),
    ("الوادي الجديد", "New Valley"),
    ("مطروح", "Matrouh"),
    ("شمال سيناء", "North Sinai"),
    ("جنوب سيناء", "South Sinai"),
]


def placeholder_fee() -> Decimal:
    raw = str(getattr(settings, "SHIPPING_FEE", "0") or "0").strip()
    try:
        fee = Decimal(raw)
    except InvalidOperation as exc:
        raise CommandError(f"SHIPPING_FEE must be a number, got {raw!r}.") from exc
    if fee < 0:
        raise CommandError("SHIPPING_FEE cannot be negative.")
    return fee.quantize(Decimal("0.01"))


class Command(BaseCommand):
    help = "Seed Egypt's 27 governorates as shipping zones (placeholder fee from SHIPPING_FEE)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force", action="store_true", help="Reset names, order and fee to the seed values."
        )

    def handle(self, *args, force=False, **options):
        fee = placeholder_fee()
        created = updated = 0
        for index, (name_ar, name_en) in enumerate(GOVERNORATES, start=1):
            zone = ShippingZone.objects.filter(
                Q(governorate_ar=name_ar) | Q(governorate_en=name_en)
            ).first()
            if zone is None:
                ShippingZone.objects.create(
                    governorate_ar=name_ar, governorate_en=name_en, fee_egp=fee, order=index
                )
                created += 1
            elif force:
                zone.governorate_ar, zone.governorate_en = name_ar, name_en
                zone.order, zone.fee_egp = index, fee
                zone.save()
                updated += 1
        self.stdout.write(
            self.style.SUCCESS(
                f"Shipping zones: {created} created, {updated} reset "
                f"({len(GOVERNORATES)} governorates, placeholder fee {fee} EGP)."
            )
        )
        if fee == 0:
            self.stdout.write(
                "Fees are 0 (SHIPPING_FEE placeholder). Set real fees in Orders → Shipping zones."
            )
