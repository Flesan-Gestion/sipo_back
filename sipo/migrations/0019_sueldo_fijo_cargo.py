from django.db import migrations, models


def migrate_sueldo_fijo(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE sipo_rango_sueldo_cargo
            SET sueldo = COALESCE(NULLIF(sueldo_min, 0), NULLIF(sueldo_max, 0), 1)
            WHERE sueldo IS NULL
            """
        )


class Migration(migrations.Migration):

    dependencies = [
        ('sipo', '0018_rango_sueldo_cargo'),
    ]

    operations = [
        migrations.AddField(
            model_name='siporangosueldocargo',
            name='sueldo',
            field=models.PositiveIntegerField(null=True),
        ),
        migrations.RunPython(
            migrate_sueldo_fijo,
            migrations.RunPython.noop,
            hints={'model_name': 'siporangosueldocargo'},
        ),
        migrations.AlterField(
            model_name='siporangosueldocargo',
            name='sueldo',
            field=models.PositiveIntegerField(),
        ),
        migrations.RemoveField(
            model_name='siporangosueldocargo',
            name='sueldo_min',
        ),
        migrations.RemoveField(
            model_name='siporangosueldocargo',
            name='sueldo_max',
        ),
    ]
