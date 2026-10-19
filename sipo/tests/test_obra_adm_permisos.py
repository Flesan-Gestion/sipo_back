"""Paridad legado: admin obra vs asistente en selección / aprobar contratación."""

from __future__ import annotations

from unittest.mock import MagicMock

from django.test import SimpleTestCase

from sipo.constants import SIPO_ROL_ADMIN, SIPO_ROL_OBRA, SIPO_ROL_RRHH
from sipo.services.crud import (
    user_can_aprobar_contratacion,
    user_can_seleccionar_todos,
    user_can_toggle_seleccion,
)


def _user(*, email: str, rol: int):
    user = MagicMock()
    user.is_authenticated = True
    user.email = email
    user.sip_rol_id = rol
    return user


def _obra(*, adm: str = 'adm@flesan.cl', asistente: str = 'as@flesan.cl'):
    obra = MagicMock()
    obra.cf_rrhh_sip_adm = adm
    obra.cf_rrhh_sip_as = asistente
    return obra


class ObraAdmPermisosTests(SimpleTestCase):
    def test_admin_rrhh_pueden_todo(self):
        obra = _obra()
        for rol in (SIPO_ROL_ADMIN, SIPO_ROL_RRHH):
            user = _user(email='x@flesan.cl', rol=rol)
            self.assertTrue(user_can_aprobar_contratacion(obra, user))
            self.assertTrue(user_can_seleccionar_todos(obra, user))
            self.assertTrue(user_can_toggle_seleccion(obra, user))

    def test_admin_obra_puede_aprobar_y_seleccionar_todos(self):
        obra = _obra()
        user = _user(email='adm@flesan.cl', rol=SIPO_ROL_OBRA)
        self.assertTrue(user_can_aprobar_contratacion(obra, user))
        self.assertTrue(user_can_seleccionar_todos(obra, user))
        self.assertTrue(user_can_toggle_seleccion(obra, user))

    def test_asistente_solo_toggle_individual(self):
        obra = _obra()
        user = _user(email='as@flesan.cl', rol=SIPO_ROL_OBRA)
        self.assertFalse(user_can_aprobar_contratacion(obra, user))
        self.assertFalse(user_can_seleccionar_todos(obra, user))
        self.assertTrue(user_can_toggle_seleccion(obra, user))

    def test_otro_usuario_obra_sin_permisos(self):
        obra = _obra()
        user = _user(email='otro@flesan.cl', rol=SIPO_ROL_OBRA)
        self.assertFalse(user_can_aprobar_contratacion(obra, user))
        self.assertFalse(user_can_seleccionar_todos(obra, user))
        self.assertFalse(user_can_toggle_seleccion(obra, user))
