from django.db import migrations


def number_sets(apps, schema_editor):
    """Sets are now ordered as one list (admin drag order = /sets order), not per collection."""
    Product = apps.get_model("catalog", "Product")
    sets = Product.objects.filter(is_full_set=True).order_by("collection__order", "order", "id")
    for position, product in enumerate(sets, start=1):
        if product.order != position:
            product.order = position
            product.save(update_fields=["order"])


class Migration(migrations.Migration):
    dependencies = [("catalog", "0003_set_components_and_measurements")]

    operations = [migrations.RunPython(number_sets, migrations.RunPython.noop)]
