"""Datos de la ficha que pide la inducción de seguridad (IRL).

El contacto de emergencia va a la hoja 1 de la inducción y las tallas a la entrega de EPP (hoja 7), que solo pide
talla de overol y número de calzado. Los usan el portal de la persona y el formulario de la ficha.
"""

from __future__ import annotations

import re

from ..models_ficha import CALZADO_MAX, CALZADO_MIN, TALLAS_OVEROL

CAMPOS_INDUCCION = (
    'emergencia_nombre',
    'emergencia_parentesco',
    'emergencia_telefono',
    'talla_overol',
    'numero_calzado',
)

# Obligatorios cuando la persona envía su ficha desde el portal. En el formulario de RRHH son opcionales, para no
# trabar las fichas que ya venían en curso.
OBLIGATORIOS_INDUCCION = (
    'emergencia_nombre',
    'emergencia_telefono',
    'talla_overol',
    'numero_calzado',
)



def digitos_celular(valor) -> str | None:
    """Los 8 dígitos que siguen al +56 9 de un celular chileno, o None si no lo es. Acepta «569XXXXXXXX» (como guarda la ficha el
    celular), «+56 9 XXXX XXXX», «9XXXXXXXX» y los de 8 dígitos de antes de que los celulares llevaran el 9. Es la misma regla de
    la plataforma de inducciones (lib/telefono.ts en IRL), que muestra todos los teléfonos como «+56 9 XXXX XXXX»."""
    d = re.sub(r'\D', '', '' if valor is None else str(valor)).lstrip('0')
    if re.fullmatch(r'56\d{8,9}', d):
        d = d[2:]
    if re.fullmatch(r'9\d{8}', d):
        return d[1:]
    if re.fullmatch(r'[3-9]\d{7}', d):
        return d
    return None


def normalizar_campo_induccion(campo: str, valor) -> tuple[object, str | None]:
    """Devuelve el valor listo para guardar y el error, si no sirve. Vacío se guarda como None."""
    texto = '' if valor is None else str(valor).strip()
    if not texto:
        return None, None
    if campo == 'numero_calzado':
        try:
            numero = int(texto)
        except ValueError:
            numero = None
        if numero is None or not CALZADO_MIN <= numero <= CALZADO_MAX:
            return None, f'Indique un número entre {CALZADO_MIN} y {CALZADO_MAX}.'
        return numero, None
    if campo == 'talla_overol':
        talla = texto.upper()
        if talla not in TALLAS_OVEROL:
            return None, 'Elija una talla de la lista.'
        return talla, None
    if campo == 'emergencia_telefono':
        # Igual que el celular de la persona: «569» y los 8 dígitos que siguen.
        digitos = digitos_celular(texto)
        if not digitos:
            return None, 'Indique un celular: los 8 dígitos que siguen al +56 9.'
        return f'569{digitos}', None
    if campo == 'emergencia_nombre':
        return texto[:150], None
    if campo == 'emergencia_parentesco':
        return texto[:50], None
    return texto, None


def contacto_emergencia(ficha) -> str:
    """Nombre de quien avisar, con el parentesco entre paréntesis si lo hay."""
    nombre = (getattr(ficha, 'emergencia_nombre', None) or '').strip()
    parentesco = (getattr(ficha, 'emergencia_parentesco', None) or '').strip()
    if nombre and parentesco:
        return f'{nombre} ({parentesco})'
    return nombre


def asignar_campos_induccion(ficha, data: dict, *, parcial: bool = True) -> dict:
    """Copia a la ficha los campos de la inducción que vienen en `data` y devuelve los errores por campo."""
    errores: dict[str, list[str]] = {}
    for campo in CAMPOS_INDUCCION:
        if parcial and campo not in data:
            continue
        valor, error = normalizar_campo_induccion(campo, data.get(campo))
        if error:
            errores[campo] = [error]
            continue
        setattr(ficha, campo, valor)
    return errores
