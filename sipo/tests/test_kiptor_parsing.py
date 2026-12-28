"""Tests parsing montos Kiptor (regresión $586.000 / sueldobase decimal)."""

from django.test import SimpleTestCase

from sipo.services.candidato_validaciones import parse_indicador_monto
from sipo.services.kiptor import KiptorService


class KiptorParsingTests(SimpleTestCase):
    def test_liquido_formato_chileno(self):
        self.assertEqual(KiptorService.parse_liquido_digits('586.000'), 586_000)
        self.assertEqual(KiptorService.parse_liquido_digits('586000'), 586_000)

    def test_sueldobase_decimal_us_no_infla(self):
        # Bug: strip all digits → 55243700
        self.assertEqual(
            KiptorService.parse_sueldo_base_response('552437.00', liquido=586_000),
            552_437,
        )

    def test_sueldobase_entero_json(self):
        self.assertEqual(
            KiptorService.parse_sueldo_base_response(850_000, liquido=586_000),
            850_000,
        )

    def test_sueldobase_chileno_miles(self):
        self.assertEqual(
            KiptorService.parse_sueldo_base_response('850.000', liquido=586_000),
            850_000,
        )

    def test_sueldobase_anomalo_dispara_error(self):
        with self.assertRaises(ValueError):
            KiptorService.parse_sueldo_base_response('55.243.700', liquido=586_000)

    def test_uf_punto_decimal_no_se_borra(self):
        self.assertEqual(parse_indicador_monto('41678.5'), 41678.5)
        self.assertEqual(parse_indicador_monto('41654.38'), 41654.38)
        self.assertEqual(parse_indicador_monto('41542'), 41542.0)

    def test_rut_lista_negra_no_rellena_ni_recorta(self):
        from sipo.services.candidato_validaciones import normalize_rut_lista_negra

        self.assertEqual(normalize_rut_lista_negra('9.676.775-7'), '96767757')
        self.assertEqual(normalize_rut_lista_negra('09.676.775-7'), '096767757')

    def test_uf_formato_chileno_sigue_valido(self):
        self.assertEqual(parse_indicador_monto('41.678,50'), 41678.5)
        self.assertEqual(parse_indicador_monto('41.678'), 41678.0)
        self.assertEqual(parse_indicador_monto('72.802'), 72802.0)
