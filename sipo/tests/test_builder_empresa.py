from django.test import TestCase
from rest_framework.exceptions import APIException

from sipo.services.builder_sync import elegir_empresa_builder


class ElegirEmpresaBuilderTests(TestCase):
    def test_sin_empresas(self):
        self.assertIsNone(elegir_empresa_builder([], None))

    def test_una_se_toma_sola(self):
        unica = {'id': 'a', 'nombre': 'Fai', 'rut': '1'}
        self.assertEqual(elegir_empresa_builder([unica], None), unica)

    def test_varias_exige_eleccion(self):
        empresas = [
            {'id': 'a', 'nombre': 'De Vicente', 'rut': '1'},
            {'id': 'b', 'nombre': 'Fai Sur V', 'rut': '2'},
        ]
        with self.assertRaises(APIException):
            elegir_empresa_builder(empresas, None)
        self.assertEqual(elegir_empresa_builder(empresas, 'b')['nombre'], 'Fai Sur V')
