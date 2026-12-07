from django.conf import settings
from django.core.files.storage import storages
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.core.references import next_reference


def private_storage():
    """Customer uploads live outside the public media root (spec §13.5)."""
    return storages["private"]


class LeadStatus(models.TextChoices):
    NEW = "NEW", _("New")
    CONTACTED = "CONTACTED", _("Contacted")
    PROPOSAL_SENT = "PROPOSAL_SENT", _("Proposal sent")
    WON = "WON", _("Won")
    LOST = "LOST", _("Lost")


class Country(models.TextChoices):
    """Egypt + GCC + Other (spec §9.4). Labels are bilingual for the admin."""

    EG = "EG", "مصر · Egypt"
    SA = "SA", "السعودية · Saudi Arabia"
    AE = "AE", "الإمارات · UAE"
    KW = "KW", "الكويت · Kuwait"
    QA = "QA", "قطر · Qatar"
    BH = "BH", "البحرين · Bahrain"
    OM = "OM", "عُمان · Oman"
    OTHER = "OTHER", "أخرى · Other"


def country_name(code: str, lang: str) -> str:
    label = Country(code).label if code in Country.values else code
    ar, _, en = label.partition(" · ")
    return ar if lang == "ar" else (en or ar)


class Language(models.TextChoices):
    AR = "ar", "العربية"
    EN = "en", "English"


class LeadBase(TimeStampedModel):
    """Fields shared by every lead type: workflow + attribution."""

    status = models.CharField(
        _("status"),
        max_length=20,
        choices=LeadStatus.choices,
        default=LeadStatus.NEW,
        db_index=True,
    )
    internal_notes = models.TextField(_("internal notes"), blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        limit_choices_to={"is_staff": True, "is_active": True},
        verbose_name=_("assigned to"),
    )
    language = models.CharField(
        _("language"), max_length=2, choices=Language.choices, default=Language.AR
    )
    utm = models.JSONField(_("UTM parameters"), default=dict, blank=True)

    class Meta:
        abstract = True


class QuoteRequest(LeadBase):
    """A "Request a Quote" submission from any page (spec §9.4 QuoteModal)."""

    reference = models.CharField(_("reference"), max_length=20, unique=True, editable=False)
    name = models.CharField(_("name"), max_length=120)
    phone = models.CharField(_("phone"), max_length=30)
    email = models.EmailField(_("email"), blank=True)
    organization = models.CharField(_("organization"), max_length=200, blank=True)
    country = models.CharField(_("country"), max_length=5, choices=Country.choices)
    quantity = models.PositiveIntegerField(_("quantity"), null=True, blank=True)
    message = models.TextField(_("message"), blank=True)

    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quote_requests",
        verbose_name=_("product"),
    )
    collection = models.ForeignKey(
        "catalog.Collection",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quote_requests",
        verbose_name=_("collection"),
    )
    finish = models.ForeignKey(
        "catalog.Finish",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("finish"),
    )
    # Personalization (line1, line2, style, base_finish) and its PNG snapshot — Phase 4.
    personalization = models.JSONField(_("personalization"), default=dict, blank=True)
    personalization_preview = models.FileField(
        _("personalization preview"),
        storage=private_storage,
        upload_to="quotes/previews/%Y/%m/",
        blank=True,
    )
    page_url = models.CharField(_("page URL"), max_length=500, blank=True)
    request_kind = models.CharField(
        _("request type"),
        max_length=20,
        default="quote",
        choices=[
            ("quote", _("Quote")),
            ("personalization", _("Personalization")),
            ("corporate", _("Corporate")),
        ],
    )
    request_details = models.JSONField(_("request details"), default=dict, blank=True)
    confidential = models.BooleanField(_("confidential request"), default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Quote request")
        verbose_name_plural = _("Quote requests")

    def __str__(self):
        return f"{self.reference} · {self.name}"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = next_reference("KQ")
        super().save(*args, **kwargs)


def attachment_path(instance, filename):
    from pathlib import Path
    from uuid import uuid4

    return f"requests/{instance.quote_id}/{uuid4().hex}{Path(filename).suffix.lower()}"


class QuoteAttachment(TimeStampedModel):
    quote = models.ForeignKey(QuoteRequest, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(storage=private_storage, upload_to=attachment_path)
    original_name = models.CharField(max_length=255)

    def __str__(self):
        return self.original_name


class ContactMessage(TimeStampedModel):
    """A message from the Contact page or the home-page contact form (spec §9.8, §10)."""

    class Subject(models.TextChoices):
        GENERAL = "general", "استفسار عام · General enquiry"
        QUOTE = "quote", "عرض سعر · Quote"
        CORPORATE = "corporate", "الجهات والشركات · Corporate"
        AFTER_SALES = "after_sales", "خدمة ما بعد البيع · After-sales"

    name = models.CharField(_("name"), max_length=120)
    phone = models.CharField(_("phone"), max_length=30, blank=True)
    email = models.EmailField(_("email"), blank=True)
    subject = models.CharField(
        _("subject"), max_length=20, choices=Subject.choices, default=Subject.GENERAL
    )
    message = models.TextField(_("message"))
    language = models.CharField(
        _("language"), max_length=2, choices=Language.choices, default=Language.AR
    )
    utm = models.JSONField(_("UTM parameters"), default=dict, blank=True)
    status = models.CharField(
        _("status"),
        max_length=20,
        choices=LeadStatus.choices,
        default=LeadStatus.NEW,
        db_index=True,
    )
    internal_notes = models.TextField(_("internal notes"), blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("Contact message")
        verbose_name_plural = _("Contact messages")

    def __str__(self):
        return f"{self.name} · {self.get_subject_display()}"

    def subject_label(self, lang: str) -> str:
        ar, _sep, en = self.get_subject_display().partition(" · ")
        return ar if lang == "ar" else (en or ar)
