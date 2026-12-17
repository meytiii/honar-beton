import secrets

from django.db import migrations, models


def backfill_tracking_codes(apps, schema_editor):
    TeamServiceLead = apps.get_model("cms", "TeamServiceLead")
    db_alias = schema_editor.connection.alias
    leads = TeamServiceLead.objects.using(db_alias).order_by("created_at", "id")
    for lead in leads.iterator():
        if lead.tracking_code:
            continue
        while True:
            code = f"TL-{secrets.randbelow(90000) + 10000}"
            exists = (
                TeamServiceLead.objects.using(db_alias)
                .filter(tracking_code=code)
                .exists()
            )
            if not exists:
                break
        lead.tracking_code = code
        lead.save(update_fields=["tracking_code"])


class Migration(migrations.Migration):

    dependencies = [
        ("cms", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="teamservicelead",
            name="tracking_code",
            field=models.CharField(blank=True, max_length=20, null=True),
        ),
        migrations.RunPython(backfill_tracking_codes, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="teamservicelead",
            name="tracking_code",
            field=models.CharField(db_index=True, max_length=20, unique=True),
        ),
    ]
