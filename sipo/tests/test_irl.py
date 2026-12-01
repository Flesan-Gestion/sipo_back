"""Cliente de la plataforma de inducciones (IRL): qué manda la ficha, cómo se atienden las respuestas y el correo con el enlace
que recibe la persona al aprobarse su ficha."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, TestCase, override_settings

from sipo.constants import SIPO_ROL_ADMIN, SIPO_ROL_RRHH
from sipo.models_ficha import SipoFichaIngreso
from sipo.services import irl
from sipo.services.fichas import aprobar_ficha, user_can_reenviar_induccion


def _ficha(**extra):
    datos = dict(
        id=1234,
        rut='9.678.773-7',
        nombres='Pedro',
        apellido_paterno='Soto',
        apellido_materno='Muñoz',
        fecha_nacimiento=date(1968, 3, 14),
        estado_civil='Casado',
        telefono='56912345678',
        email_personal='pedro.soto@ejemplo.cl',
        correo_colaborador=None,
        domicilio='Calle Ejemplo',
        numero_direccion='123',
        num_depto=None,
        villa=None,
        comuna='Puente Alto',
        centro_costo_id='CC001',
        razon_social_id='76123456-7',
        cargo='Trazador',
        fecha_ingreso=date(2026, 11, 16),
        emergencia_nombre='María Muñoz',
        emergencia_parentesco='esposa',
        emergencia_telefono='+56 9 8765 4321',
        talla_overol='L',
        numero_calzado=42,
        creado_por='rrhh@flesan.cl',
        correo_admin_obra='jefe.terreno@flesan.cl',
        obra='Obra Ejemplo',
        centro_costo_nombre='Obra Ejemplo',
    )
    datos.update(extra)
    return SimpleNamespace(**datos)


def _respuesta(status, cuerpo):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = cuerpo
    return r


@override_settings(IRL_API_URL='https://irl.ejemplo', IRL_API_TOKEN='token-de-prueba')
class ClienteIrlTests(SimpleTestCase):
    def test_sin_configuracion_no_llama(self):
        with override_settings(IRL_API_URL='', IRL_API_TOKEN=''):
            self.assertFalse(irl.irl_configurado())
            with self.assertRaises(irl.IrlError) as ctx:
                irl.crear_induccion(_ficha())
            self.assertEqual(ctx.exception.motivo, 'sin_configurar')

    @patch('sipo.services.irl._cargo_sap', return_value='50001234')
    @patch('sipo.services.irl.requests.request')
    def test_crear_manda_los_datos_de_la_ficha_con_el_token(self, request, _cargo):
        request.return_value = _respuesta(201, {'induccionId': 'abc', 'estado': 'seleccionado', 'url': 'https://irl.ejemplo/i/x'})
        r = irl.crear_induccion(_ficha())
        self.assertEqual(r['url'], 'https://irl.ejemplo/i/x')
        metodo, url = request.call_args.args
        self.assertEqual(metodo, 'POST')
        self.assertEqual(url, 'https://irl.ejemplo/api/integracion/sipo/fichas/1234/induccion')
        self.assertEqual(request.call_args.kwargs['headers']['Authorization'], 'Bearer token-de-prueba')
        cuerpo = request.call_args.kwargs['json']
        self.assertEqual(cuerpo['fechaNacimiento'], '1968-03-14')
        self.assertEqual(cuerpo['centroCostoCodigo'], 'CC001')
        self.assertEqual(cuerpo['cargoSapCodigo'], '50001234')
        self.assertEqual(cuerpo['emergenciaNombre'], 'María Muñoz (esposa)')
        self.assertEqual(cuerpo['direccion'], 'Calle Ejemplo 123, Puente Alto')
        self.assertEqual(cuerpo['numeroCalzado'], 42)
        self.assertEqual(cuerpo['jefeTerrenoCorreo'], 'jefe.terreno@flesan.cl')

    @patch('sipo.services.irl._cargo_sap', return_value=None)
    @patch('sipo.services.irl.requests.request')
    def test_un_rechazo_de_irl_trae_su_mensaje_y_motivo(self, request, _cargo):
        request.return_value = _respuesta(409, {'error': 'El cargo no tiene formularios.', 'motivo': 'sin_cargo'})
        with self.assertRaises(irl.IrlError) as ctx:
            irl.crear_induccion(_ficha())
        self.assertEqual(ctx.exception.motivo, 'sin_cargo')
        self.assertEqual(ctx.exception.status, 409)
        self.assertIn('cargo', ctx.exception.mensaje)

    @patch('sipo.services.irl.requests.request')
    def test_estado_sin_induccion_es_none(self, request):
        request.return_value = _respuesta(404, {'error': 'Esta ficha no tiene inducción en IRL.', 'motivo': 'sin_induccion'})
        self.assertIsNone(irl.estado_induccion(1234))

    @patch('sipo.services.irl.requests.request', side_effect=irl.requests.ConnectionError('sin red'))
    def test_anular_no_falla_si_irl_no_responde(self, _request):
        irl.anular_induccion(1234, 'Documentos incompletos', 'rrhh@flesan.cl')


@override_settings(IRL_API_URL='https://irl.ejemplo', IRL_API_TOKEN='token-de-prueba')
class EnviarInduccionPorCorreoTests(SimpleTestCase):
    @patch('sipo.services.notifications.send_sipo_email', return_value={'sent': True})
    @patch('sipo.services.irl.crear_induccion')
    def test_crea_la_induccion_y_envia_el_enlace_a_la_persona(self, crear, enviar):
        crear.return_value = {
            'induccionId': 'abc',
            'estado': 'seleccionado',
            'url': 'https://irl.ejemplo/i/x',
            'venceAt': '2026-12-11T23:13:19.203Z',
        }
        r = irl.enviar_induccion_por_correo(_ficha())
        self.assertEqual(r, {'enviado': True, 'correo': 'pedro.soto@ejemplo.cl', 'error': None})
        mensaje = enviar.call_args.args[0]
        self.assertEqual(mensaje.intended_recipients, ['pedro.soto@ejemplo.cl'])
        self.assertIn('https://irl.ejemplo/i/x', mensaje.html_body)
        self.assertIn('11/12/2026', mensaje.html_body)
        self.assertIn('Obra Ejemplo', mensaje.html_body)
        self.assertEqual(mensaje.inline_images[0][0], 'qr_induccion')

    @patch('sipo.services.notifications.send_sipo_email')
    @patch('sipo.services.irl.crear_induccion', side_effect=irl.IrlError('El cargo no tiene formularios.', 'sin_cargo', 409))
    def test_si_irl_rechaza_no_envia_y_devuelve_el_motivo(self, _crear, enviar):
        r = irl.enviar_induccion_por_correo(_ficha())
        self.assertFalse(r['enviado'])
        self.assertIn('cargo', r['error'])
        enviar.assert_not_called()

    @patch('sipo.services.irl.crear_induccion')
    def test_sin_correo_de_la_persona_no_llama_a_irl(self, crear):
        r = irl.enviar_induccion_por_correo(_ficha(email_personal=None, correo_colaborador=None))
        self.assertFalse(r['enviado'])
        crear.assert_not_called()

    @patch('sipo.services.notifications.send_sipo_email')
    @patch('sipo.services.irl.crear_induccion', return_value={'induccionId': 'abc', 'estado': 'en_firma', 'url': None})
    def test_sin_enlace_no_envia(self, _crear, enviar):
        self.assertFalse(irl.enviar_induccion_por_correo(_ficha())['enviado'])
        enviar.assert_not_called()


class ReenviarInduccionPermisoTests(SimpleTestCase):
    def test_solo_rrhh_o_admin_y_con_la_ficha_aprobada(self):
        aprobada = SimpleNamespace(estado=SipoFichaIngreso.ESTADO_APROBADA)
        pendiente = SimpleNamespace(estado=SipoFichaIngreso.ESTADO_PENDIENTE_RRHH)
        rrhh = SimpleNamespace(sip_rol_id=SIPO_ROL_RRHH)
        self.assertTrue(user_can_reenviar_induccion(aprobada, rrhh))
        self.assertTrue(user_can_reenviar_induccion(aprobada, SimpleNamespace(sip_rol_id=SIPO_ROL_ADMIN)))
        self.assertFalse(user_can_reenviar_induccion(pendiente, rrhh))
        self.assertFalse(user_can_reenviar_induccion(aprobada, SimpleNamespace(sip_rol_id=None)))


@patch('sipo.services.fichas.user_can_aprobar_ficha', return_value=True)
class AprobarFichaEnviaInduccionTests(TestCase):
    def _aprobar(self, ficha):
        user = SimpleNamespace(email='rrhh@flesan.cl', sip_rol_id=SIPO_ROL_RRHH)
        with patch('sipo.services.fichas.get_ficha_for_user', return_value=ficha):
            return aprobar_ficha(ficha_id=ficha.id, user=user)

    @override_settings(IRL_API_URL='https://irl.ejemplo', IRL_API_TOKEN='token-de-prueba')
    @patch(
        'sipo.services.irl.enviar_induccion_por_correo',
        return_value={'enviado': False, 'correo': 'p@ejemplo.cl', 'error': 'IRL no responde.'},
    )
    def test_al_quedar_aprobada_envia_la_induccion_y_un_error_no_la_desaprueba(self, enviar, _puede):
        ficha = SipoFichaIngreso.objects.create(estado=SipoFichaIngreso.ESTADO_PENDIENTE_RRHH, email_personal='p@ejemplo.cl')
        r = self._aprobar(ficha)
        enviar.assert_called_once()
        self.assertEqual(r.estado, SipoFichaIngreso.ESTADO_APROBADA)
        self.assertEqual(r.induccion_irl['error'], 'IRL no responde.')
        ficha.refresh_from_db()
        self.assertEqual(ficha.estado, SipoFichaIngreso.ESTADO_APROBADA)

    @override_settings(IRL_API_URL='', IRL_API_TOKEN='')
    @patch('sipo.services.irl.enviar_induccion_por_correo')
    def test_sin_irl_aprueba_sin_enviar(self, enviar, _puede):
        ficha = SipoFichaIngreso.objects.create(estado=SipoFichaIngreso.ESTADO_PENDIENTE_RRHH, email_personal='p@ejemplo.cl')
        r = self._aprobar(ficha)
        enviar.assert_not_called()
        self.assertIsNone(getattr(r, 'induccion_irl', None))
