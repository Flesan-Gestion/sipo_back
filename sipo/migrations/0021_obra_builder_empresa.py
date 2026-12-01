from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sipo', '0020_ficha_emergencia_tallas'),
    ]

    operations = [
        migrations.CreateModel(
            name='SipoObraBuilderEmpresa',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sip_id', models.PositiveIntegerField(unique=True)),
                ('empresa_id', models.CharField(max_length=64)),
                ('empresa_nombre', models.CharField(blank=True, max_length=255)),
                ('empresa_rut', models.CharField(blank=True, max_length=20)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={'db_table': 'sipo_obra_builder_empresa'},
        ),
    ]
