from django.db import migrations

TEXTS = {
    "title_ar": "جميع الأطقم",
    "title_en": "All sets",
    "subtitle_ar": "اكتشفوا مجموعات متكاملة، وتفاصيل تليق بمكتبكم",
    "subtitle_en": "Discover complete collections, with details worthy of your office",
    "corporate_title_ar": "تحتاجون تجهيزاً لجهتكم؟",
    "corporate_title_en": "Fitting out your organization?",
    "corporate_button_ar": "طلب مؤسسي",
    "corporate_button_en": "Corporate request",
}


def seed(apps, schema_editor):
    """The home page starts with the approved design's wording (Arabic and English)."""
    HomePage = apps.get_model("core", "HomePage")
    page, _created = HomePage.objects.get_or_create(pk=1)
    changed = [field for field, value in TEXTS.items() if not getattr(page, field)]
    for field in changed:
        setattr(page, field, TEXTS[field])
    if changed:
        page.save(update_fields=changed)


class Migration(migrations.Migration):
    dependencies = [("core", "0003_homepage")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
