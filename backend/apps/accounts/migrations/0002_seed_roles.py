from django.db import migrations


BUILTIN_ROLES = {
    "SuperAdmin": ["*"],
    "SalesManager": [
        "catalog.manage",
        "quotes.respond",
        "orders.view",
        "orders.set_shipping",
        "orders.edit_post_deposit",
        "orders.change_status",
        "payments.record_manual",
        "payments.update_status",
        "specialists.manage",
        "cms.manage",
        "reports.view",
    ],
    "OrderOperator": [
        "orders.view",
        "orders.set_shipping",
        "orders.change_status",
        "payments.record_manual",
        "payments.update_status",
    ],
    "ContentManager": [
        "catalog.manage",
        "specialists.manage",
        "cms.manage",
    ],
}


def seed_roles(apps, schema_editor):
    AdminRole = apps.get_model("accounts", "AdminRole")
    for name, permissions in BUILTIN_ROLES.items():
        AdminRole.objects.update_or_create(
            name=name,
            defaults={"permissions": permissions},
        )


def unseed_roles(apps, schema_editor):
    AdminRole = apps.get_model("accounts", "AdminRole")
    AdminRole.objects.filter(name__in=BUILTIN_ROLES).delete()


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]

    operations = [migrations.RunPython(seed_roles, unseed_roles)]
