"""Contacto de emergencia y tallas de la ficha, que pide la inducción de seguridad (IRL)."""

import uuid
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from sipo.models_ficha import SipoFichaIngreso
from sipo.models_ficha_acceso import SipoFichaAcceso
from sipo.services.ficha_induccion import (
    OBLIGATORIOS_INDUCCION,
    asignar_campos_induccion,
    contacto_emergencia,
    normalizar_campo_induccion,
)
from sipo.services.ficha_portal import guardar_ficha_publica, resumen_ficha


class NormalizarCampoInduccionTests(SimpleTestCase):
    def test_vacio_se_guarda_como_none(self):
        for campo in ('emergencia_nombre', 'emergencia_telefono', 'talla_overol', 'numero_calzado'):
            self.assertEqual(normalizar_campo_induccion(campo, '  '), (None, None))
            self.assertEqual(normalizar_campo_induccion(campo, None), (None, None))

    def test_numero_calzado_dentro_del_rango(self):
        self.assertEqual(normalizar_campo_induccion('numero_calzado', '42'), (42, None))
        self.assertIsNotNone(normalizar_campo_induccion('numero_calzado', '20')[1])
        self.assertIsNotNone(normalizar_campo_induccion('numero_calzado', 'cuarenta')[1])

    def test_talla_en_mayusculas_y_de_la_lista(self):
        self.assertEqual(normalizar_campo_induccion('talla_overol', 'xl'), ('XL', None))
        self.assertIsNotNone(normalizar_campo_induccion('talla_overol', '52')[1])

    def test_telefono_de_emergencia_como_celular_569(self):
        # Igual que el celular de la persona: «569» y 8 dígitos (IRL lo muestra como «+56 9 XXXX XXXX»).
        for escrito in ('+56 9 8765 4321', '56987654321', '987654321', '87654321'):
            self.assertEqual(normalizar_campo_induccion('emergencia_telefono', escrito), ('56987654321', None))
        self.assertIsNotNone(normalizar_campo_induccion('emergencia_telefono', '1234')[1])
        self.assertIsNotNone(normalizar_campo_induccion('emergencia_telefono', '22 345 6789')[1])  # fijo


class AsignarCamposInduccionTests(SimpleTestCase):
    def test_parcial_solo_cambia_lo_que_viene(self):
        ficha = SimpleNamespace(emergencia_nombre='ANTES', talla_overol='M')
        self.assertEqual(asignar_campos_induccion(ficha, {'talla_overol': 'l'}), {})
        self.assertEqual(ficha.talla_overol, 'L')
        self.assertEqual(ficha.emergencia_nombre, 'ANTES')

    def test_devuelve_los_errores_por_campo(self):
        errores = asignar_campos_induccion(SimpleNamespace(), {'numero_calzado': '99'})
        self.assertIn('numero_calzado', errores)

    def test_contacto_de_emergencia_con_y_sin_parentesco(self):
        ficha = SimpleNamespace(emergencia_nombre='María Muñoz', emergencia_parentesco='esposa')
        self.assertEqual(contacto_emergencia(ficha), 'María Muñoz (esposa)')
        ficha.emergencia_parentesco = ''
        self.assertEqual(contacto_emergencia(ficha), 'María Muñoz')


def _datos_personales(**extra):
    datos = {
        'nombres': 'Pedro',
        'apellido_paterno': 'Soto',
        'apellido_materno': 'Muñoz',
        'rut': '9.678.773-7',
        'genero': 'M',
        'tratamiento': 'Sr.',
        'fecha_nacimiento': '1968-03-14',
        'edad': '58',
        'nacionalidad': 'Chilena',
        'pais_nacimiento': 'Chile',
        'region_nacimiento': 'Metropolitana',
        'afp': 'Habitat',
        'isapre_fonasa': 'FONASA A',
        'jubilado': 'false',
        'estado_civil': 'Casado',
        'telefono': '56912345678',
        'domicilio': 'Calle Ejemplo',
        'numero_direccion': '123',
        'region': 'Metropolitana',
        'ciudad': 'Santiago',
        'comuna': 'Puente Alto',
        'email_personal': 'pedro.soto@ejemplo.cl',
        'metodo_pago': 'Cuenta Corriente',
        'banco': 'Banco Estado',
        'numero_cuenta': '123456',
        'enviar': '1',
    }
    datos.update(extra)
    return datos


@patch('sipo.services.rut_validation.validar_rut_activo', return_value={'activo': False})
class PortalFichaInduccionTests(TestCase):
    def _acceso(self):
        ficha = SipoFichaIngreso.objects.create(
            estado=SipoFichaIngreso.ESTADO_PENDIENTE_DATOS_COLABORADOR,
            doc_domicilio='fichas_ingreso/adjuntos/domicilio.pdf',
            doc_afp='fichas_ingreso/adjuntos/afp.pdf',
            doc_salud='fichas_ingreso/adjuntos/salud.pdf',
            doc_cedula='fichas_ingreso/adjuntos/cedula.pdf',
        )
        acceso = SipoFichaAcceso.objects.create(
            ficha_id=ficha.id,
            token=uuid.uuid4(),
            expira_at=timezone.now() + timedelta(days=7),
        )
        return ficha, acceso

    def test_enviar_exige_contacto_de_emergencia_y_tallas(self, _rut):
        _, acceso = self._acceso()
        with self.assertRaises(ValidationError) as ctx:
            guardar_ficha_publica(token=str(acceso.token), data=_datos_personales(), files={})
        for campo in OBLIGATORIOS_INDUCCION:
            self.assertIn(campo, ctx.exception.detail)

    def test_enviar_guarda_los_datos_de_la_induccion(self, _rut):
        ficha, acceso = self._acceso()
        datos = _datos_personales(
            emergencia_nombre='María Muñoz',
            emergencia_parentesco='Esposa',
            emergencia_telefono='+56 9 8765 4321',
            talla_overol='l',
            numero_calzado='42',
        )
        self.assertEqual(
            guardar_ficha_publica(token=str(acceso.token), data=datos, files={}),
            {'estado': SipoFichaAcceso.COMPLETADO},
        )
        ficha.refresh_from_db()
        self.assertEqual(ficha.talla_overol, 'L')
        self.assertEqual(ficha.numero_calzado, 42)
        self.assertEqual(ficha.emergencia_telefono, '56987654321')
        self.assertEqual(ficha.estado, SipoFichaIngreso.ESTADO_PENDIENTE_RRHH)

    def test_un_valor_invalido_no_se_guarda_ni_en_borrador(self, _rut):
        ficha, acceso = self._acceso()
        with self.assertRaises(ValidationError) as ctx:
            guardar_ficha_publica(
                token=str(acceso.token),
                data={'numero_calzado': '99', 'enviar': '0'},
                files={},
            )
        self.assertIn('numero_calzado', ctx.exception.detail)
        ficha.refresh_from_db()
        self.assertIsNone(ficha.numero_calzado)

    @patch('sipo.services.candidato_maestros.get_candidato_maestros', return_value={})
    def test_el_resumen_trae_los_datos_y_las_opciones(self, _maestros, _rut):
        _, acceso = self._acceso()
        resumen = resumen_ficha(str(acceso.token))
        # La inducción no se ofrece en el portal: el enlace llega por correo al aprobarse la ficha.
        self.assertIn('induccion_por_correo', resumen)
        self.assertNotIn('induccion_disponible', resumen)
        self.assertIn('talla_overol', resumen['datos'])
        self.assertIn('numero_calzado', resumen['datos'])
        self.assertIn('L', resumen['opciones_induccion']['tallas_overol'])
