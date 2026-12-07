from django.core.management.base import BaseCommand

from apps.core.roles import sync_roles


class Command(BaseCommand):
    help = "Create or update the Admin and Sales groups and their permissions (spec §10.2)."

    def handle(self, *args, **options):
        admin, sales = sync_roles()
        self.stdout.write(
            self.style.SUCCESS(
                f"Admin: {admin.permissions.count()} permissions · "
                f"Sales: {sales.permissions.count()} permissions"
            )
        )
