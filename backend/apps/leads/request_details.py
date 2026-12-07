from datetime import timedelta
from pathlib import Path

from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from django.utils import timezone
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

# Engraving lettering offered on the personalization page (frontend lib/nameplate.ts).
# Arabic scripts, then the Latin typefaces (for a name written in English).
ENGRAVING_STYLES = [
    "classic",
    "naskh",
    "ruqaa",
    "nastaliq",
    "kufi",
    "modern",
    "lora",
    "baskerville",
    "inter",
]


class PersonalizationDetails(serializers.Serializer):
    # name = engraved text; logo / signature = the customer's file, reviewed by the designers.
    mode = serializers.ChoiceField(
        choices=["name", "logo", "signature"], required=False, default="name"
    )
    line1 = serializers.CharField(max_length=60, allow_blank=True, required=False, default="")
    line2 = serializers.CharField(max_length=80, allow_blank=True, required=False)
    style = serializers.ChoiceField(choices=ENGRAVING_STYLES, required=False, default="classic")
    # The lettering's display name (e.g. "رقعة"), so the team reads it without a lookup.
    style_name = serializers.CharField(max_length=40, allow_blank=True, required=False)
    # The piece's finish slug (any catalog finish, e.g. "walnut-black").
    base_finish = serializers.SlugField(max_length=120, allow_blank=True, required=False)
    engraving = serializers.CharField(max_length=40, allow_blank=True, required=False)
    notes = serializers.CharField(max_length=1000, allow_blank=True, required=False)

    def validate(self, attrs):
        if attrs.get("mode", "name") == "name" and not attrs.get("line1", "").strip():
            raise serializers.ValidationError(
                {"line1": "Please enter the name / يرجى كتابة الاسم"}
            )
        return attrs


class CorporateDetails(serializers.Serializer):
    job_title = serializers.CharField(max_length=120)
    city = serializers.CharField(max_length=120)
    offices = serializers.IntegerField(min_value=1, max_value=100000)
    customization = serializers.ChoiceField(choices=["none", "name", "logo", "emblem"])
    required_date = serializers.DateField()

    def validate_required_date(self, value):
        if value < timezone.localdate() + timedelta(days=7):
            raise serializers.ValidationError(
                "Please allow at least 7 days / يرجى اختيار موعد بعد ٧ أيام على الأقل"
            )
        return value.isoformat()


def validate_attachment(file):
    if file.size > 10 * 1024 * 1024:
        raise serializers.ValidationError("Maximum file size: 10 MB / الحد الأقصى ١٠ ميجابايت")
    suffix = Path(file.name).suffix.lower()
    allowed = {
        ".png": {"image/png"},
        ".jpg": {"image/jpeg"},
        ".jpeg": {"image/jpeg"},
        ".pdf": {"application/pdf"},
        ".svg": {"image/svg+xml"},
        ".ai": {
            "application/pdf",
            "application/postscript",
            "application/illustrator",
            "application/octet-stream",
        },
    }
    if suffix not in allowed or file.content_type not in allowed[suffix]:
        raise serializers.ValidationError("Use PNG, JPG, SVG, PDF or AI / صيغة الملف غير مدعومة")
    try:
        if suffix in {".png", ".jpg", ".jpeg"}:
            with Image.open(file) as image:
                expected = "PNG" if suffix == ".png" else "JPEG"
                if image.format != expected:
                    raise ValueError("Image format mismatch")
                image.verify()
        else:
            content = file.read()
            if suffix == ".svg":
                if b"<!DOCTYPE" in content.upper() or b"<!ENTITY" in content.upper():
                    raise ValueError("Unsupported SVG declarations")
                if ElementTree.fromstring(content, forbid_dtd=True).tag.split("}")[-1] != "svg":
                    raise ValueError("Invalid SVG")
            elif not content.startswith(b"%PDF-") and not (
                suffix == ".ai" and content.startswith(b"%!PS-Adobe")
            ):
                raise ValueError("Invalid document signature")
    except (
        ValueError,
        OSError,
        ElementTree.ParseError,
        DefusedXmlException,
        UnidentifiedImageError,
        Image.DecompressionBombError,
    ) as error:
        raise serializers.ValidationError("Invalid file / الملف غير صالح") from error
    finally:
        file.seek(0)
    return file
