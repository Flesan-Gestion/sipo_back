from django.db import models


class SipoObraBuilderEmpresa(models.Model):
    """Empresa Builder elegida para el alta de trabajadores de una solicitud."""

    sip_id = models.PositiveIntegerField(unique=True)
    empresa_id = models.CharField(max_length=64)
    empresa_nombre = models.CharField(max_length=255, blank=True)
    empresa_rut = models.CharField(max_length=20, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sipo_obra_builder_empresa'
