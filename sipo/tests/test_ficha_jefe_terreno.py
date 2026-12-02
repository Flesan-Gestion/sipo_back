"""Ficha de Ingreso: flujo Jefe de Terreno → Colaborador → RRHH y rangos de sueldo por cargo."""

from __future__ import annotations

import tempfile
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.test import APIRequestFactory, force_authenticate

from sipo.constants import EXTERNAL_CODE_PAIS_CHILE, EXTERNAL_CODE_PAIS_GRUPO_2
from sipo.models_ficha import SipoFichaIngreso
from sipo.models_rango_sueldo import SipoRangoSueldoCargo
from sipo.services.fichas import (
    apply_ficha_scope,
    create_ficha,
    update_ficha,
    user_can_editar_ficha,
)
from sipo.services.jefe_terreno import get_contexto_jefe_terreno
from sipo.services.rangos_sueldo import validar_sueldo_rango_cargo
from sipo.tests.test_fichas import _admin_user, _jefe_user, _response_payload, _rrhh_user
from sipo.views_cargos_horarios import SipoConfigRangoSueldoDetailView, SipoConfigRangosSueldoView
from sipo.views_ficha import (
    SipoFichaContextoJefeTerrenoView,
    SipoFichaRangosSueldoView,
    SipoFichasListCreateView,
)

JEFE_EMAIL = 'jefe@flesan.cl'

COLABORADOR_SAP = {
    'user_id': '200100',
    'nombre': 'JUAN PEREZ SOTO',
    'empresa': 'FAI5',
    'centro_costo': 'FAI5R70024FAI5',
    'nombre_centro_costo': 'DS19 SAN GERONIMO II OBRA',
}

MAESTRO_G2 = {
    'external_code_empresa': 'FAI5',
    'nombre_empresa': 'CONSTRUCTORA FAI V SPA',
    'nombre_cc': 'DS19 SAN GERONIMO II OBRA',
    'external_code_pais': EXTERNAL_CODE_PAIS_GRUPO_2,
}


def _datos_parte_inicial(**overrides):
    data = {
        'solo_supervisor': '1',
        'cargo': 'Maestro Primera',
        'fecha_ingreso': '2026-11-10',
        'correo_colaborador': 'colaborador@flesan.cl',
        'sueldo_liquido': '800000',
        'tipo_contrato': 'Plazo Fijo',
        'termino_contrato': '2027-02-10',
        'horario': 'H1',
    }
    data.update(overrides)
    return data


def _sap(colaborador=COLABORADOR_SAP, maestro=MAESTRO_G2):
    return (
        patch('sipo.services.jefe_terreno._colaborador_por_correo', return_value=colaborador),
        patch('sipo.services.jefe_terreno._maestro_cc', return_value=maestro),
    )


class ContextoJefeTerrenoTests(TestCase):
    def test_cc_grupo2_desde_sap(self):
        p_colab, p_maestro = _sap()
        with p_colab, p_maestro:
            ctx = get_contexto_jefe_terreno('Jefe@Flesan.cl ')
        self.assertTrue(ctx['cc_valido'])
        self.assertEqual(ctx['centro_costo_id'], 'FAI5R70024FAI5')
        self.assertEqual(ctx['razon_social_id'], 'FAI5')
        self.assertEqual(ctx['jefe_user_id'], '200100')
        self.assertEqual(ctx['jefe_correo'], JEFE_EMAIL)
        self.assertEqual(ctx['jefe_label'], f'JUAN PEREZ SOTO ({JEFE_EMAIL})')

    def test_sin_contrato_sap(self):
        p_colab, p_maestro = _sap(colaborador=None)
        with p_colab, p_maestro:
            ctx = get_contexto_jefe_terreno(JEFE_EMAIL)
        self.assertFalse(ctx['encontrado'])
        self.assertFalse(ctx['cc_valido'])
        self.assertIn('RRHH', ctx['mensaje'])

    def test_cc_fuera_de_grupo2_no_se_asigna(self):
        p_colab, p_maestro = _sap(maestro={**MAESTRO_G2, 'external_code_pais': EXTERNAL_CODE_PAIS_CHILE})
        with p_colab, p_maestro:
            ctx = get_contexto_jefe_terreno(JEFE_EMAIL)
        self.assertTrue(ctx['encontrado'])
        self.assertFalse(ctx['cc_valido'])
        self.assertEqual(ctx['centro_costo_id'], '')
        self.assertEqual(ctx['jefe_user_id'], '200100')


@patch(
    'sipo.services.maestros.get_cargos_by_empresa',
    return_value=[{'external_code': '50001', 'nombre': 'ALBAÑIL', 'area_personal': ''}],
)
class ContextoJefeTerrenoViewTests(TestCase):
    def _get(self):
        request = APIRequestFactory().get('/api/sipo/fichas/contexto-jefe-terreno/')
        force_authenticate(request, user=_jefe_user(JEFE_EMAIL))
        return _response_payload(SipoFichaContextoJefeTerrenoView.as_view()(request))

    def test_trae_cargos_de_su_razon_social(self, cargos):
        p_colab, p_maestro = _sap()
        with p_colab, p_maestro:
            ctx = self._get()
        cargos.assert_called_once_with('FAI5')
        self.assertEqual(ctx['cargos'][0]['nombre'], 'ALBAÑIL')

    def test_sin_contrato_sap_no_trae_cargos(self, cargos):
        p_colab, p_maestro = _sap(colaborador=None)
        with p_colab, p_maestro:
            ctx = self._get()
        cargos.assert_not_called()
        self.assertEqual(ctx['cargos'], [])


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(), SIP_EMAIL_ENABLED=False)
@patch('sipo.services.fichas.resolve_ficha_catalog_fields', return_value={})
class JefeTerrenoCreaFichaTests(TestCase):
    def setUp(self):
        self.jefe = _jefe_user(JEFE_EMAIL)

    @patch('sipo.services.pais_segregation.lookup_pais_empresa_cc', return_value=EXTERNAL_CODE_PAIS_GRUPO_2)
    def test_cc_y_jefe_vienen_de_sap(self, _pais, _labels):
        p_colab, p_maestro = _sap()
        with p_colab, p_maestro:
            ficha = create_ficha(
                data=_datos_parte_inicial(razon_social_id='OTRA', centro_costo_id='OTRO'),
                files={},
                user=self.jefe,
            )
        self.assertEqual(ficha.estado, SipoFichaIngreso.ESTADO_PENDIENTE_DATOS_COLABORADOR)
        self.assertEqual(ficha.centro_costo_id, 'FAI5R70024FAI5')
        self.assertEqual(ficha.razon_social_id, 'FAI5')
        self.assertEqual(ficha.jefe_user_id, '200100')
        self.assertEqual(ficha.jefe_nombre, 'JUAN PEREZ SOTO')
        self.assertEqual(ficha.correo_jefe_directo, JEFE_EMAIL)
        self.assertEqual(ficha.correo_admin_obra, JEFE_EMAIL)
        self.assertEqual(ficha.creado_por, JEFE_EMAIL)

    def test_sin_cc_sap_rrhh_completa_despues(self, _labels):
        p_colab, p_maestro = _sap(colaborador=None)
        with p_colab, p_maestro:
            ficha = create_ficha(data=_datos_parte_inicial(), files={}, user=self.jefe)
        self.assertIsNone(ficha.centro_costo_id)
        self.assertIsNone(ficha.razon_social_id)
        self.assertIsNone(ficha.jefe_user_id)
        self.assertEqual(ficha.correo_admin_obra, JEFE_EMAIL)

    def test_no_crea_ficha_completa(self, _labels):
        data = _datos_parte_inicial()
        data.pop('solo_supervisor')
        with self.assertRaises(PermissionDenied):
            create_ficha(data=data, files={}, user=self.jefe)

    @patch('sipo.serializers_ficha.resolve_catalog_label', side_effect=lambda _f, v: v)
    def test_endpoint_fuerza_parte_inicial(self, _label, _labels):
        factory = APIRequestFactory()
        data = _datos_parte_inicial()
        data.pop('solo_supervisor')
        request = factory.post('/api/sipo/fichas/', data, format='multipart')
        force_authenticate(request, user=self.jefe)
        p_colab, p_maestro = _sap(colaborador=None)
        with p_colab, p_maestro:
            response = SipoFichasListCreateView.as_view()(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payload = _response_payload(response)
        self.assertEqual(payload['estado'], SipoFichaIngreso.ESTADO_PENDIENTE_DATOS_COLABORADOR)
        self.assertEqual(payload['correo_admin_obra'], JEFE_EMAIL)


@patch('sipo.services.fichas.resolve_ficha_catalog_fields', return_value={})
class JefeTerrenoEdicionTests(TestCase):
    def setUp(self):
        self.jefe = _jefe_user(JEFE_EMAIL)
        self.propia = SipoFichaIngreso.objects.create(
            estado=SipoFichaIngreso.ESTADO_PENDIENTE_DATOS_COLABORADOR,
            creado_por=JEFE_EMAIL,
            correo_admin_obra=JEFE_EMAIL,
            centro_costo_id='FAI5R70024FAI5',
            razon_social_id='FAI5',
            cargo='Maestro Primera',
            sueldo_liquido=800000,
        )
        self.ajena = SipoFichaIngreso.objects.create(
            estado=SipoFichaIngreso.ESTADO_PENDIENTE_RRHH,
            creado_por='otro@flesan.cl',
            correo_admin_obra='otro.jefe@flesan.cl',
            cargo='Ayudante',
        )

    def test_ve_solo_las_suyas(self, _labels):
        ids = set(apply_ficha_scope(SipoFichaIngreso.objects.all(), self.jefe).values_list('id', flat=True))
        self.assertIn(self.propia.id, ids)
        self.assertNotIn(self.ajena.id, ids)

    def test_edita_solo_antes_de_rrhh(self, _labels):
        self.assertTrue(user_can_editar_ficha(self.propia, self.jefe))
        self.propia.estado = SipoFichaIngreso.ESTADO_PENDIENTE_RRHH
        self.assertFalse(user_can_editar_ficha(self.propia, self.jefe))

    def test_edicion_no_cambia_cc_ni_jefe(self, _labels):
        ficha = update_ficha(
            ficha_id=self.propia.id,
            data={
                'cargo': 'Maestro Primera',
                'sueldo_liquido': '850000',
                'centro_costo_id': 'HACK',
                'jefe_user_id': '1',
            },
            files={},
            user=self.jefe,
        )
        self.assertEqual(ficha.sueldo_liquido, 850000)
        self.assertEqual(ficha.centro_costo_id, 'FAI5R70024FAI5')
        self.assertIsNone(ficha.jefe_user_id)


@override_settings(MEDIA_ROOT=tempfile.mkdtemp(), SIP_EMAIL_ENABLED=False)
@patch('sipo.services.fichas.resolve_ficha_catalog_fields', return_value={})
class RangoSueldoFichaTests(TestCase):
    def setUp(self):
        SipoRangoSueldoCargo.objects.create(cargo='MAESTRO PRIMERA', sueldo=800000)
        self.jefe = _jefe_user(JEFE_EMAIL)
        self.admin = _admin_user()

    def test_validacion_por_cargo(self, _labels):
        self.assertIsNone(validar_sueldo_rango_cargo(cargo=' maestro  primera ', sueldo='800000'))
        self.assertIsNone(validar_sueldo_rango_cargo(cargo='Sin rango', sueldo='100'))
        mensaje = validar_sueldo_rango_cargo(cargo='Maestro Primera', sueldo='650000')
        self.assertIn('$800.000', mensaje)

    def test_crear_fuera_de_rango_bloquea(self, _labels):
        p_colab, p_maestro = _sap(colaborador=None)
        with p_colab, p_maestro:
            with self.assertRaises(APIException) as ctx:
                create_ficha(
                    data=_datos_parte_inicial(sueldo_liquido='1000000'),
                    files={},
                    user=self.jefe,
                )
        self.assertIn('debe ser', str(ctx.exception.detail))
        self.assertFalse(SipoFichaIngreso.objects.exists())

    def test_update_sin_cambio_de_sueldo_no_revalida(self, _labels):
        ficha = SipoFichaIngreso.objects.create(
            estado=SipoFichaIngreso.ESTADO_PENDIENTE_RRHH,
            creado_por=JEFE_EMAIL,
            cargo='Maestro Primera',
            sueldo_liquido=650000,
        )
        with patch('sipo.services.fichas.get_scope_for_user', return_value={'is_admin': True}):
            ficha = update_ficha(
                ficha_id=ficha.id,
                data={'cargo': 'Maestro Primera', 'sueldo_liquido': '650000', 'observaciones': 'ok'},
                files={},
                user=self.admin,
            )
        self.assertEqual(ficha.observaciones, 'ok')

    def test_update_cambio_fuera_de_rango_bloquea(self, _labels):
        ficha = SipoFichaIngreso.objects.create(
            estado=SipoFichaIngreso.ESTADO_PENDIENTE_DATOS_COLABORADOR,
            creado_por=JEFE_EMAIL,
            cargo='Maestro Primera',
            sueldo_liquido=800000,
        )
        with self.assertRaises(APIException):
            update_ficha(
                ficha_id=ficha.id,
                data={'cargo': 'Maestro Primera', 'sueldo_liquido': '950000'},
                files={},
                user=self.jefe,
            )


@patch('sipo.views_cargos_horarios.get_cargos_catalogo', return_value=[])
class RangoSueldoConfigTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.admin = _admin_user()

    def _call(self, view, method, path, data=None, user=None, **kwargs):
        request = getattr(self.factory, method)(path, data or {}, format='json')
        force_authenticate(request, user=user or self.admin)
        return view.as_view()(request, **kwargs)

    def test_admin_crud(self, _catalogo):
        path = '/api/sipo/config/rangos-sueldo/'
        response = self._call(
            SipoConfigRangosSueldoView, 'post', path,
            {'cargo': ' Operador ', 'sueldo': 600000},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rango = _response_payload(response)
        self.assertEqual(rango['cargo'], 'OPERADOR')
        self.assertEqual(rango['sueldo'], 600000)
        self.assertEqual(rango['actualizado_por'], 'admin@flesan.cl')

        duplicado = self._call(
            SipoConfigRangosSueldoView, 'post', path,
            {'cargo': 'operador', 'sueldo': 1},
        )
        self.assertEqual(duplicado.status_code, status.HTTP_400_BAD_REQUEST)

        detail = f'{path}{rango["id"]}/'
        editado = self._call(
            SipoConfigRangoSueldoDetailView, 'put', detail,
            {'cargo': 'Operador', 'sueldo': 650000},
            rango_id=rango['id'],
        )
        self.assertEqual(editado.status_code, status.HTTP_200_OK)
        self.assertEqual(SipoRangoSueldoCargo.objects.get(pk=rango['id']).sueldo, 650000)

        listado = self._call(SipoConfigRangosSueldoView, 'get', path)
        self.assertEqual(len(_response_payload(listado)['rangos']), 1)

        eliminado = self._call(SipoConfigRangoSueldoDetailView, 'delete', detail, rango_id=rango['id'])
        self.assertEqual(eliminado.status_code, status.HTTP_200_OK)
        self.assertFalse(SipoRangoSueldoCargo.objects.exists())

    def test_rrhh_no_mantiene_rangos(self, _catalogo):
        response = self._call(
            SipoConfigRangosSueldoView, 'get', '/api/sipo/config/rangos-sueldo/', user=_rrhh_user()
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_jefe_terreno_lee_rangos_en_ficha(self, _catalogo):
        SipoRangoSueldoCargo.objects.create(cargo='OPERADOR', sueldo=600000)
        response = self._call(
            SipoFichaRangosSueldoView, 'get', '/api/sipo/fichas/rangos-sueldo/', user=_jefe_user()
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(_response_payload(response)[0]['cargo'], 'OPERADOR')
        self.assertEqual(_response_payload(response)[0]['sueldo'], 600000)
