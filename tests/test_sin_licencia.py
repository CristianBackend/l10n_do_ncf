# -*- coding: utf-8 -*-
from odoo.tests import tagged

from .common import NcfCommon


@tagged('post_install', '-at_install')
class TestSinLicencia(NcfCommon):
    """El modulo ya no exige la licencia vieja.

    Quien da el acceso es la plataforma e-CF (clave de API y plan activo). El
    validador que comprobaba la licencia vieja ya no existe en DNS, asi que si
    siguiera siendo un requisito la base se quedaria sin poder registrar un
    rango nuevo de la DGII ni facturar, y sin forma de arreglarlo. Aqui se fija
    que una base SIN ningun dato de licencia pueda trabajar.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Por si una clase padre dejara alguna: base sin licencia, ni
        # configurada, ni valida, ni expirada.
        cls.env['l10n_do_ncf.license.config'].sudo().search([]).unlink()

    def test_el_fixture_no_monta_licencia(self):
        """Los datos de prueba ya no necesitan una licencia valida."""
        self.assertFalse(
            self.env['l10n_do_ncf.license.config'].sudo().search_count([]))

    def test_crear_secuencia_sin_licencia(self):
        sequence = self.env['l10n_do_ncf.sequence'].create({
            'ncf_type_id': self._ncf_type('02').id,
            'company_id': self.company.id,
            'range_from': 1,
            'range_to': 100,
        })
        self.assertEqual(sequence.state, 'draft')

    def test_activar_secuencia_sin_licencia(self):
        sequence = self.env['l10n_do_ncf.sequence'].create({
            'ncf_type_id': self._ncf_type('02').id,
            'company_id': self.company.id,
            'range_from': 1,
            'range_to': 100,
        })
        sequence.action_activate()
        self.assertEqual(sequence.state, 'active')

    def test_ampliar_rango_sin_licencia(self):
        """Escribir un campo critico de la secuencia no pide licencia."""
        sequence = self._create_ncf_sequence('02', range_to=100)
        sequence.write({'range_to': 500})
        self.assertEqual(sequence.range_to, 500)

    def test_confirmar_factura_sin_licencia(self):
        self._create_ncf_sequence('02')
        invoice = self._create_invoice(self.partner_consumer, post=True)
        self.assertEqual(invoice.state, 'posted')
        self.assertEqual(invoice.l10n_do_ncf_number, 'B0200000001')
        self.assertEqual(invoice.l10n_do_fiscal_status, 'valid')

    def test_confirmar_factura_con_rnc_sin_licencia(self):
        self._create_ncf_sequence('01')
        invoice = self._create_invoice(self.partner_taxpayer, post=True)
        self.assertEqual(invoice.state, 'posted')
        self.assertEqual(invoice.l10n_do_ncf_number, 'B0100000001')

    def test_get_next_ncf_sin_licencia(self):
        """La toma directa del numero (POS y Registro Unico) tampoco la pide."""
        sequence = self._create_ncf_sequence('02')
        self.assertEqual(sequence.get_next_ncf(), 'B0200000001')

    def test_el_panel_no_habla_de_licencia(self):
        """El panel local ya no publica el estado de la licencia."""
        data = self.env['l10n_do_ncf.dashboard'].get_dashboard_data()
        self.assertNotIn('license', data)

    def test_el_modelo_de_licencia_sigue_en_pie(self):
        """No se borra: las bases en produccion tienen filas que conservar."""
        Licencia = self.env['l10n_do_ncf.license.config'].sudo()
        fila = Licencia.create({
            'license_key': 'VIEJA-2024',
            'company_rnc': '131793916',
            'company_id': self.company.id,
            'status': 'expired',
        })
        self.assertEqual(fila.license_key, 'VIEJA-2024')
        self.assertEqual(fila.status, 'expired')
        # Y una licencia expirada guardada no estorba a nadie.
        self._create_ncf_sequence('02')
        invoice = self._create_invoice(self.partner_consumer, post=True)
        self.assertEqual(invoice.state, 'posted')
