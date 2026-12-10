import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


def private_storage():
    from django.core.files.storage import storages

    return storages["private"]


class TryOn(TimeStampedModel):
    """A customer's desk photo with one of our sets rendered onto it ("Try it on your desk").

    The photo and the result are private files, reachable only through the request's unguessable
    id, and are deleted after TRYON_KEEP_DAYS.
    """

    class Status(models.TextChoices):
        QUEUED = "queued", _("Queued")
        RUNNING = "running", _("Rendering")
        DONE = "done", _("Done")
        FAILED = "failed", _("Failed")
        UNAVAILABLE = "unavailable", _("Not set up on this server")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    product = models.ForeignKey(
        "catalog.Product", on_delete=models.CASCADE, related_name="+", verbose_name=_("product")
    )
    finish = models.ForeignKey(
        "catalog.Finish",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("finish"),
    )
    photo = models.ImageField(_("desk photo"), upload_to="tryon/photos/%Y/%m/", storage=private_storage)
    # The four desk corners as [x, y] fractions of the photo (0–1, origin top-left).
    corners = models.JSONField(_("desk corners"))
    desk_width_cm = models.PositiveSmallIntegerField(
        _("desk width (cm)"), validators=[MinValueValidator(40), MaxValueValidator(400)]
    )
    # From the photo's EXIF before it was re-encoded (35 mm-equivalent focal length), if any.
    focal_35mm = models.FloatField(null=True, blank=True)
    status = models.CharField(_("status"), max_length=12, choices=Status.choices, default=Status.QUEUED)
    result = models.ImageField(
        _("result"), upload_to="tryon/results/%Y/%m/", storage=private_storage, blank=True
    )
    lighting = models.JSONField(_("lighting"), default=dict, blank=True)
    # Internal detail for staff; customers see a short generic message.
    error = models.CharField(_("error"), max_length=300, blank=True)
    language = models.CharField(max_length=2, default="ar")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Desk try-on")
        verbose_name_plural = _("Desk try-ons")

    def __str__(self):
        return f"{self.product} · {self.get_status_display()}"

    def delete_files(self):
        for field in (self.photo, self.result):
            if field:
                field.delete(save=False)
