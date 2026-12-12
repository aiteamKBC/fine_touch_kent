from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class ReviewKind(models.TextChoices):
    """Two kinds of customer feedback, shown together in the admin."""

    ORDER = "ORDER", _("Order rating")  # تقييم طلب — stars + (optional) linked order
    SITE = "SITE", _("Site note")  # ملاحظة عن الموقع — a general note, no stars needed


class Review(TimeStampedModel):
    """Customer feedback. Anyone may submit (with or without a purchase); an order can be
    linked when the customer arrives from their order page. The admin replies and decides
    whether it appears on the site among «آراء عملائنا»."""

    kind = models.CharField(
        _("feedback type"),
        max_length=8,
        choices=ReviewKind.choices,
        default=ReviewKind.ORDER,
        db_index=True,
    )

    # Optional link to a real order — set only when a valid order reference + token is supplied.
    order = models.ForeignKey(
        "orders.Order",
        verbose_name=_("order"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )
    product = models.ForeignKey(
        "catalog.Product",
        verbose_name=_("product"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )

    # Guest author — there are no customer accounts. Keep the public name short, e.g. "أحمد م.".
    author_name = models.CharField(_("name"), max_length=120)
    author_email = models.EmailField(_("email"), blank=True)
    author_phone = models.CharField(_("phone"), max_length=30, blank=True)

    rating = models.PositiveSmallIntegerField(
        _("rating"),
        null=True,
        blank=True,
        help_text=_("1–5 stars. Left blank for a site note."),
    )
    comment = models.TextField(_("comment"), blank=True)
    image = models.ImageField(_("photo"), upload_to="reviews/", blank=True)

    language = models.CharField(_("language"), max_length=5, default="ar")

    # The customer ticked "show my short name and comment". The admin still makes the final call.
    consent_display = models.BooleanField(_("customer allowed display"), default=False)
    is_published = models.BooleanField(_("shown on site"), default=False, db_index=True)

    # Admin reply, shown back to the customer on their review.
    reply = models.TextField(_("reply to customer"), blank=True)
    replied_at = models.DateTimeField(_("replied at"), null=True, blank=True)
    replied_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("replied by"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    internal_notes = models.TextField(_("internal notes"), blank=True)
    utm = models.JSONField(_("UTM parameters"), default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("customer review")
        verbose_name_plural = _("customer reviews")
        indexes = [models.Index(fields=["is_published", "kind"])]

    def __str__(self):
        stars = f"{self.rating}/5" if self.rating else "—"
        return f"{self.author_name or _('Review')} ({stars})"

    @property
    def is_replied(self) -> bool:
        return bool(self.reply.strip())

    @property
    def stars(self) -> int:
        return int(self.rating or 0)

    def mark_replied(self, user):
        """Stamp who replied and when, the first time a reply is written."""
        if self.is_replied and not self.replied_at:
            self.replied_at = timezone.now()
            if user and user.is_authenticated:
                self.replied_by = user
        elif not self.is_replied:
            self.replied_at = None
            self.replied_by = None
