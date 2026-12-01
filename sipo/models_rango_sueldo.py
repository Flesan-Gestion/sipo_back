from django.db import models


class SipoRangoSueldoCargo(models.Model):
    cargo = models.CharField(max_length=255, unique=True)
    sueldo = models.PositiveIntegerField()
    actualizado_por = models.CharField(max_length=150, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sipo_rango_sueldo_cargo'
        ordering = ['cargo']
