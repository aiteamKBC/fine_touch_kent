from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from .models import ReferenceCounter


def next_reference(prefix: str) -> str:
    """Allocate the next reference, e.g. ``next_reference("KQ")`` → ``KQ-2026-000123``.

    Row-locked so concurrent requests never share a number (spec §9.4, §9.6, §10).
    """
    year = timezone.localdate().year
    for _attempt in range(3):
        try:
            with transaction.atomic():
                counter, _ = ReferenceCounter.objects.select_for_update().get_or_create(
                    prefix=prefix, year=year
                )
                ReferenceCounter.objects.filter(pk=counter.pk).update(last=F("last") + 1)
                counter.refresh_from_db(fields=["last"])
                return f"{prefix}-{year}-{counter.last:06d}"
        except IntegrityError:  # two first-of-the-year requests raced on get_or_create
            continue
    raise RuntimeError(f"Could not allocate a {prefix} reference")
