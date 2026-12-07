from django.db import migrations


def seed(apps, schema_editor):
    """Catalogue section on the home page: right after “pieces”, before “materials”.

    The other sections keep their order; only a free slot between the two is used.
    """
    Section = apps.get_model("core", "HomeSection")
    pieces = Section.objects.filter(key="pieces").first()
    materials = Section.objects.filter(key="materials").first()
    if pieces and materials and materials.order - pieces.order >= 2:
        order = (pieces.order + materials.order) // 2
    else:
        order = (pieces.order if pieces else 80) + 5
    Section.objects.get_or_create(key="catalogue", defaults={"order": order})
    Catalogue = apps.get_model("core", "Catalogue")
    Catalogue.objects.get_or_create(pk=1)


def unseed(apps, schema_editor):
    apps.get_model("core", "HomeSection").objects.filter(key="catalogue").delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0009_catalogue")]
    operations = [migrations.RunPython(seed, unseed)]
