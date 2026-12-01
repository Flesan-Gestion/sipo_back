"""Cliente de la plataforma de inducciones de seguridad (IRL).

Cuando RRHH aprueba la ficha, SIPO le pide a IRL que cree la inducción con los datos de la ficha y le envía a la persona, por
correo, el enlace personal que responde IRL. Ese correo es su única entrada: con el mismo enlace vuelve las veces que quiera y
sigue donde quedó. En el detalle de la ficha se ve el avance y el estado del enlace, y RRHH puede reenviar el correo (IRL crea
un enlace nuevo y el anterior deja de servir). La sección 7 de la declaración de salud se marca solo en IRL. Si la ficha se
rechaza, IRL anula la inducción.

IRL autentica a SIPO con un token de servicio (settings.IRL_API_TOKEN, igual a SIPO_API_TOKEN en IRL). Sin
IRL_API_URL o IRL_API_TOKEN, la ficha funciona igual y la inducción la hace el jefe de obra en la tablet.
"""

from __future__ import annotations

import logging

import requests
from django.conf import settings

from .ficha_induccion import contacto_emergencia

logger = logging.getLogger(__name__)

TIMEOUT_S = 15


class IrlError(Exception):
    """IRL no respondió o rechazó la llamada. `motivo` viene de IRL (p. ej. «sin_cargo», «ya_vigente»)."""

    def __init__(self, mensaje: str, motivo: str | None = None, status: int | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.motivo = motivo
        self.status = status


def irl_configurado() -> bool:
    return bool(getattr(settings, 'IRL_API_URL', '') and getattr(settings, 'IRL_API_TOKEN', ''))


def _exigir_configuracion() -> None:
    if not irl_configurado():
        raise IrlError('La inducción a distancia aún no está disponible.', 'sin_configurar')


def _llamar(metodo: str, ruta: str, cuerpo: dict | None = None) -> dict:
    _exigir_configuracion()
    url = f"{settings.IRL_API_URL}/api/integracion/sipo/{ruta.lstrip('/')}"
    try:
        r = requests.request(
            metodo,
            url,
            json=cuerpo,
            headers={'Authorization': f'Bearer {settings.IRL_API_TOKEN}'},
            timeout=TIMEOUT_S,
        )
    except requests.RequestException as exc:
        logger.warning('IRL no responde (%s %s): %s', metodo, ruta, exc)
        raise IrlError('La plataforma de inducciones no responde. Intenta de nuevo en unos minutos.', 'no_disponible') from exc
    try:
        data = r.json()
    except ValueError:
        data = {}
    if r.status_code >= 400:
        mensaje = data.get('error') if isinstance(data, dict) else None
        motivo = data.get('motivo') if isinstance(data, dict) else None
        raise IrlError(mensaje or f'IRL respondió {r.status_code}.', motivo, r.status_code)
    return data if isinstance(data, dict) else {}


def _cargo_sap(ficha) -> str | None:
    """Código SAP del cargo de la ficha (la ficha guarda el nombre): IRL lo usa para saber qué hoja 3.1 le corresponde."""
    nombre = (ficha.cargo or '').strip().lower()
    if not nombre or not ficha.razon_social_id:
        return None
    from .maestros import get_cargos_by_empresa

    for cargo in get_cargos_by_empresa(ficha.razon_social_id):
        if (cargo.get('nombre') or '').strip().lower() == nombre and cargo.get('external_code'):
            return cargo['external_code']
    return None


def datos_para_irl(ficha) -> dict:
    """Lo que IRL necesita de la ficha para crear la inducción (hojas 1 y 2, segundo factor y personas de la obra)."""
    calle = ' '.join(p for p in (ficha.domicilio, ficha.numero_direccion) if p)
    direccion = ', '.join(
        p for p in (calle, f'depto {ficha.num_depto}' if ficha.num_depto else '', ficha.villa, ficha.comuna) if p
    )
    return {
        'rut': ficha.rut,
        'nombres': ficha.nombres,
        'apellidoPaterno': ficha.apellido_paterno,
        'apellidoMaterno': ficha.apellido_materno,
        'fechaNacimiento': ficha.fecha_nacimiento.isoformat() if ficha.fecha_nacimiento else None,
        'estadoCivil': ficha.estado_civil,
        'telefono': ficha.telefono,
        'correo': ficha.email_personal or ficha.correo_colaborador,
        'direccion': direccion or None,
        'centroCostoCodigo': ficha.centro_costo_id,
        'cargoSapCodigo': _cargo_sap(ficha),
        'cargoNombre': ficha.cargo,
        'fechaIngreso': ficha.fecha_ingreso.isoformat() if ficha.fecha_ingreso else None,
        'emergenciaNombre': contacto_emergencia(ficha) or None,
        'emergenciaTelefono': ficha.emergencia_telefono,
        'tallaOverol': ficha.talla_overol,
        'numeroCalzado': ficha.numero_calzado,
        'creadoPor': ficha.creado_por,
        # El jefe de terreno que pidió la ficha: IRL lo deja como jefe de terreno de la inducción si en SAP tiene ese cargo.
        'jefeTerrenoCorreo': ficha.correo_admin_obra,
    }


def crear_induccion(ficha) -> dict:
    """Crea (o recupera) la inducción de la ficha en IRL: {'induccionId', 'estado', 'url'}. `url` es el enlace personal para el
    teléfono; cada llamada entrega uno nuevo y el anterior deja de servir."""
    _exigir_configuracion()  # antes de leer el código del cargo (consulta la base del sistema anterior)
    return _llamar('POST', f'fichas/{ficha.id}/induccion', datos_para_irl(ficha))


def estado_induccion(ficha_id: int) -> dict | None:
    """Avance, declaración de salud y sección 7 de la inducción de la ficha; None si la ficha aún no tiene inducción."""
    try:
        return _llamar('GET', f'fichas/{ficha_id}')
    except IrlError as exc:
        if exc.status == 404:
            return None
        raise


def correo_de_la_persona(ficha) -> str:
    """A dónde va el enlace de la inducción: el correo personal que la persona dejó en su ficha (o el que puso quien la creó)."""
    return (ficha.email_personal or ficha.correo_colaborador or '').strip()


_MOTIVOS_SIN_ENVIO = {
    'SIP_EMAIL_ENABLED=False': 'El envío de correos está deshabilitado en SIPO.',
    'sin_destinatarios': 'La ficha no tiene correo de la persona.',
    'html_vacio': 'No se pudo armar el correo.',
}


def enviar_induccion_por_correo(ficha) -> dict:
    """Crea (o recupera) la inducción de la ficha en IRL y le envía a la persona el correo con su enlace personal. Se usa al aprobar
    la ficha y al reenviar el correo. No lanza: devuelve {'enviado', 'correo', 'error'} para que la aprobación siga aunque IRL o el
    correo fallen (RRHH ve el motivo y puede reintentar con «Reenviar correo»)."""
    correo = correo_de_la_persona(ficha)
    if not irl_configurado():
        return {'enviado': False, 'correo': correo, 'error': 'La plataforma de inducciones no está conectada a SIPO.'}
    if not correo:
        return {'enviado': False, 'correo': '', 'error': 'La ficha no tiene correo de la persona: no se puede enviar su inducción.'}
    try:
        induccion = crear_induccion(ficha)
    except IrlError as exc:
        logger.warning('IRL no creó la inducción de la ficha %s: %s', ficha.id, exc.mensaje)
        return {'enviado': False, 'correo': correo, 'error': exc.mensaje}
    if not induccion.get('url'):
        return {
            'enviado': False,
            'correo': correo,
            'error': 'La inducción de esta persona ya no se puede hacer en el teléfono (está en firma o cerrada).',
        }
    from .notifications import send_email_induccion_irl

    envio = send_email_induccion_irl(ficha, url=induccion['url'], vence_at=induccion.get('venceAt'))
    if not envio.get('sent'):
        motivo = envio.get('reason') or envio.get('error') or ''
        return {'enviado': False, 'correo': correo, 'error': _MOTIVOS_SIN_ENVIO.get(motivo) or f'No se pudo enviar el correo. {motivo}'.strip()}
    return {'enviado': True, 'correo': correo, 'error': None}


def anular_induccion(ficha_id: int, motivo: str, por: str) -> None:
    """La ficha se rechazó: IRL anula la inducción. Si IRL no responde, se registra y la ficha sigue rechazada igual (la
    inducción puede anularse a mano en IRL)."""
    if not irl_configurado():
        return
    try:
        _llamar('POST', f'fichas/{ficha_id}/anular', {'motivo': f'Ficha rechazada en SIPO: {motivo}'[:300], 'por': por})
    except IrlError as exc:
        logger.warning('No se pudo anular en IRL la inducción de la ficha %s: %s', ficha_id, exc.mensaje)
