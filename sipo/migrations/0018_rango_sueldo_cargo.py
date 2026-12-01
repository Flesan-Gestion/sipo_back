from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sipo', '0017_rol_jefe_terreno'),
    ]

    operations = [
        migrations.CreateModel(
            name='SipoRangoSueldoCargo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cargo', models.CharField(max_length=255, unique=True)),
                ('sueldo_min', models.PositiveIntegerField()),
                ('sueldo_max', models.PositiveIntegerField()),
                ('actualizado_por', models.CharField(blank=True, max_length=150, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={'db_table': 'sipo_rango_sueldo_cargo', 'ordering': ['cargo']},
        ),
    ]
