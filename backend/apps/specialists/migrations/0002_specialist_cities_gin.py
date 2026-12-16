from django.db import migrations


def create_gin_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(
            "CREATE INDEX IF NOT EXISTS specialist_operating_cities_gin "
            "ON specialists_specialist USING GIN (operating_cities);"
        )


def drop_gin_index(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(
            "DROP INDEX IF EXISTS specialist_operating_cities_gin;"
        )


class Migration(migrations.Migration):
    dependencies = [
        ("specialists", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_gin_index, drop_gin_index),
    ]
