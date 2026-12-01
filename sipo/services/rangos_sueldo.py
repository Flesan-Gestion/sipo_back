"""Sueldo líquido fijo por cargo para la Ficha de Ingreso."""

from __future__ import annotations

from rest_framework.exceptions import NotFound, ValidationError

from ..models_rango_sueldo import SipoRangoSueldoCargo
from .candidato_validaciones import parse_sueldo


def normalizar_cargo(cargo: str | None) -> str:
    return ' '.join(str(cargo or '').split()).upper()


def _fmt_clp(monto: int) -> str:
    return f'${monto:,}'.replace(',', '.')


def serializar_rango(rango: SipoRangoSueldoCargo) -> dict:
    return {
        'id': rango.id,
        'cargo': rango.cargo,
        'sueldo': rango.sueldo,
        'actualizado_por': rango.actualizado_por,
        'updated_at': rango.updated_at.isoformat() if rango.updated_at else None,
    }


def list_rangos_sueldo() -> list[dict]:
    return [serializar_rango(r) for r in SipoRangoSueldoCargo.objects.order_by('cargo')]


def get_rango_cargo(cargo: str | None) -> SipoRangoSueldoCargo | None:
    nombre = normalizar_cargo(cargo)
    if not nombre:
        return None
    return SipoRangoSueldoCargo.objects.filter(cargo=nombre).first()


def validar_sueldo_rango_cargo(*, cargo, sueldo) -> str | None:
    """Mensaje de error si el sueldo no coincide con el del cargo; None si no aplica o cumple."""
    if sueldo in (None, ''):
        return None
    rango = get_rango_cargo(cargo)
    if rango is None:
        return None
    monto = parse_sueldo(sueldo)
    if monto == rango.sueldo:
        return None
    return (
        f'El sueldo líquido para {rango.cargo} debe ser {_fmt_clp(rango.sueldo)}.'
    )


def guardar_rango_sueldo(
    *,
    cargo: str,
    sueldo: int,
    actualizado_por: str | None,
    rango_id: int | None = None,
) -> dict:
    nombre = normalizar_cargo(cargo)
    if not nombre:
        raise ValidationError({'cargo': ['Debe seleccionar un cargo.']})
    duplicado = SipoRangoSueldoCargo.objects.filter(cargo=nombre)
    if rango_id:
        duplicado = duplicado.exclude(pk=rango_id)
    if duplicado.exists():
        raise ValidationError({'cargo': ['El cargo ya tiene un sueldo definido.']})

    if rango_id:
        rango = SipoRangoSueldoCargo.objects.filter(pk=rango_id).first()
        if rango is None:
            raise NotFound('Sueldo no encontrado.')
    else:
        rango = SipoRangoSueldoCargo()
    rango.cargo = nombre
    rango.sueldo = sueldo
    rango.actualizado_por = (actualizado_por or '').strip().lower() or None
    rango.save()
    return serializar_rango(rango)


def eliminar_rango_sueldo(rango_id: int) -> None:
    deleted, _ = SipoRangoSueldoCargo.objects.filter(pk=rango_id).delete()
    if not deleted:
        raise NotFound('Sueldo no encontrado.')
