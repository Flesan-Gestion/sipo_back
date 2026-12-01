from django.db import migrations, models


class Migration(migrations.Migration):
    """Contacto de emergencia y tallas para la inducción de seguridad (IRL)."""

    dependencies = [
        ('sipo', '0019_sueldo_fijo_cargo'),
    ]

    operations = [
        migrations.AddField(
            model_name='sipofichaingreso',
            name='emergencia_nombre',
            field=models.CharField(blank=True, max_length=150, null=True),
        ),
        migrations.AddField(
            model_name='sipofichaingreso',
            name='emergencia_parentesco',
            field=models.CharField(blank=True, max_length=50, null=True),
        ),
        migrations.AddField(
            model_name='sipofichaingreso',
            name='emergencia_telefono',
            field=models.CharField(blank=True, max_length=30, null=True),
        ),
        migrations.AddField(
            model_name='sipofichaingreso',
            name='talla_overol',
            field=models.CharField(blank=True, max_length=10, null=True),
        ),
        migrations.AddField(
            model_name='sipofichaingreso',
            name='numero_calzado',
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
    ]
