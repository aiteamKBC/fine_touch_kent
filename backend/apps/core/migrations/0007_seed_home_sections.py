from django.db import migrations


def seed(apps, schema_editor):
    Section = apps.get_model("core", "HomeSection")
    for order, key in enumerate(
        [
            "navigation",
            "hero",
            "services",
            "promos",
            "sets",
            "story",
            "signature",
            "categories",
            "pieces",
            "materials",
            "contact",
            "footer",
        ]
    ):
        Section.objects.get_or_create(key=key, defaults={"order": order * 10})


class Migration(migrations.Migration):
    dependencies = [("core", "0006_home_section_editor")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
