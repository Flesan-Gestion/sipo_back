"""Centro de costo, razón social y jefatura del Jefe de Terreno según SAP (tabla colaboradores)."""

from __future__ import annotations

import logging

from django.db import connections
from django.db.utils import OperationalError, ProgrammingError

from ..models import SapMaestroEmpresaDepUnCc
from .pais_segregation import is_grupo2_pais, normalize_pais
from .personal_planta import personal_planta_label

logger = logging.getLogger(__name__)

SIP_DB = 'sip_db'

_SQL_COLABORADOR_POR_CORREO = """
    SELECT
        CAST(user_id AS UNSIGNED) AS user_id,
        TRIM(CONCAT_WS(' ',
            NULLIF(TRIM(first_name), ''),
            NULLIF(TRIM(middle_name), ''),
            NULLIF(TRIM(last_name), ''),
            NULLIF(TRIM(second_last_name), '')
        )) AS nombre,
        TRIM(COALESCE(empresa, '')) AS empresa,
        TRIM(COALESCE(centro_costo, '')) AS centro_costo,
        TRIM(COALESCE(nombre_centro_costo, '')) AS nombre_centro_costo
    FROM colaboradores
    WHERE empl_status = '41111'
      AND (LOWER(TRIM(correo_flesan)) = %s OR LOWER(TRIM(correo_gmail)) = %s)
    ORDER BY (LOWER(TRIM(correo_flesan)) = %s) DESC, fecha_ingreso_date DESC
    LIMIT 1
"""


def _colaborador_por_correo(correo: str) -> dict | None:
    try:
        with connections[SIP_DB].cursor() as cursor:
            cursor.execute(_SQL_COLABORADOR_POR_CORREO, [correo, correo, correo])
            row = cursor.fetchone()
    except (OperationalError, ProgrammingError, KeyError) as exc:
        logger.warning('No se pudo buscar al Jefe de Terreno %s en colaboradores: %s', correo, exc)
        return None
    if not row:
        return None
    user_id, nombre, empresa, centro_costo, nombre_cc = row
    uid = str(user_id or '').strip()
    if uid.endswith('.0'):
        uid = uid[:-2]
    return {
        'user_id': uid,
        'nombre': str(nombre or '').strip(),
        'empresa': str(empresa or '').strip(),
        'centro_costo': str(centro_costo or '').strip(),
        'nombre_centro_costo': str(nombre_cc or '').strip(),
    }


def _maestro_cc(centro_costo: str, empresa: str) -> dict | None:
    try:
        rows = list(
            SapMaestroEmpresaDepUnCc.objects.using(SIP_DB)
            .filter(external_code_cc=centro_costo, status_cc='A', status_departamento='A')
            .values('external_code_empresa', 'nombre_empresa', 'nombre_cc', 'external_code_pais')[:10]
        )
    except (OperationalError, ProgrammingError) as exc:
        logger.warning('No se pudo leer maestro CC %s: %s', centro_costo, exc)
        return None
    if not rows:
        return None
    for row in rows:
        if (row.get('external_code_empresa') or '').strip() == empresa:
            return row
    return rows[0]


def get_contexto_jefe_terreno(email: str | None) -> dict:
    correo = (email or '').strip().lower()
    ctx = {
        'encontrado': False,
        'cc_valido': False,
        'jefe_user_id': '',
        'jefe_nombre': '',
        'jefe_correo': correo,
        'jefe_label': correo,
        'razon_social_id': '',
        'razon_social_nombre': '',
        'centro_costo_id': '',
        'centro_costo_nombre': '',
        'external_code_pais': '',
        'mensaje': '',
    }
    if not correo:
        ctx['mensaje'] = 'Usuario sin correo en sesión.'
        return ctx

    colaborador = _colaborador_por_correo(correo)
    if colaborador is None:
        ctx['mensaje'] = (
            'No encontramos tu contrato activo en SAP. '
            'RRHH completará el centro de costo y la jefatura.'
        )
        return ctx

    ctx.update(
        encontrado=True,
        jefe_user_id=colaborador['user_id'],
        jefe_nombre=colaborador['nombre'],
        jefe_label=personal_planta_label(colaborador['nombre'], correo),
    )

    cc = colaborador['centro_costo']
    maestro = _maestro_cc(cc, colaborador['empresa']) if cc else None
    if maestro is None:
        ctx['mensaje'] = (
            f'Tu centro de costo en SAP ({cc or "sin CC"}) no está activo en el maestro. '
            'RRHH lo completará.'
        )
        return ctx

    pais = normalize_pais(maestro.get('external_code_pais'))
    if not is_grupo2_pais(pais):
        ctx['mensaje'] = (
            f'Tu centro de costo en SAP ({cc}) no pertenece a Grupo 2. RRHH lo completará.'
        )
        return ctx

    ctx.update(
        cc_valido=True,
        razon_social_id=(maestro.get('external_code_empresa') or '').strip(),
        razon_social_nombre=(maestro.get('nombre_empresa') or '').strip(),
        centro_costo_id=cc,
        centro_costo_nombre=(
            (maestro.get('nombre_cc') or '').strip() or colaborador['nombre_centro_costo']
        ),
        external_code_pais=pais or '',
    )
    return ctx


def campos_ficha_jefe_terreno(email: str | None) -> dict:
    """Campos RS/CC/jefatura que se fijan en la ficha creada por el Jefe de Terreno."""
    correo = (email or '').strip().lower()
    ctx = get_contexto_jefe_terreno(correo)
    campos = {
        'correo_admin_obra': correo,
        'correo_jefe_directo': correo,
        'jefe_correo': correo,
        'jefe_user_id': ctx['jefe_user_id'],
        'jefe_nombre': ctx['jefe_nombre'],
        'razon_social_id': ctx['razon_social_id'],
        'razon_social_nombre': ctx['razon_social_nombre'],
        'centro_costo_id': ctx['centro_costo_id'],
        'centro_costo_nombre': ctx['centro_costo_nombre'],
    }
    if ctx['cc_valido']:
        campos['external_code_pais'] = ctx['external_code_pais']
    return campos
