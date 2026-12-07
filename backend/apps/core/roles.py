"""
Admin roles (spec §10.2, decision Q25).

* **Admin** — every permission.
* **Sales** — view + change on lead and order models only; no add, no delete, and no
  access to Catalog, Content, Settings or Users. Which *fields* Sales may change
  (status, internal_notes, assigned_to) and the confidential-request rule are
  enforced in those models' ModelAdmins (Phases 3, 5 and 6).

Groups are synced idempotently after every ``migrate`` and by ``manage.py setup_roles``.
Members also need ``is_staff`` to log in to the admin.
"""

from django.contrib.auth.models import Group, Permission

ADMIN_GROUP = "Admin"
SALES_GROUP = "Sales"

# (app_label, model) pairs Sales works on. Models that don't exist yet are skipped.
SALES_MODELS = [
    ("leads", "quoterequest"),
    ("leads", "corporaterequest"),
    ("leads", "contactmessage"),
    ("leads", "leadfile"),
    ("orders", "order"),
    ("orders", "orderitem"),
]
SALES_ACTIONS = ("view", "change")


def sales_permissions():
    perms = Permission.objects.none()
    for app_label, model in SALES_MODELS:
        codenames = [f"{action}_{model}" for action in SALES_ACTIONS]
        perms |= Permission.objects.filter(
            content_type__app_label=app_label, codename__in=codenames
        )
    return perms


def sync_roles(*args, **kwargs):
    admin, _ = Group.objects.get_or_create(name=ADMIN_GROUP)
    admin.permissions.set(Permission.objects.all())
    sales, _ = Group.objects.get_or_create(name=SALES_GROUP)
    sales.permissions.set(sales_permissions())
    return admin, sales


def is_admin_user(user) -> bool:
    """Superusers and members of the Admin group (e.g. may see confidential requests)."""
    return bool(
        user
        and user.is_active
        and (user.is_superuser or user.groups.filter(name=ADMIN_GROUP).exists())
    )
