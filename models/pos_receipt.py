# -*- coding: utf-8 -*-
"""Ticket del punto de venta en República Dominicana (Odoo 20).

Desde Odoo 20 el ticket es una plantilla QWeb (point_of_sale.pos_order_receipt)
que se pinta en el navegador y también en el servidor (correo, autoservicio).
Los datos fiscales se arman en `l10n_do`: aquí para el servidor y en
static/src/js/pos_receipt_ncf.js para la caja. Las dos versiones devuelven las
mismas claves; las plantillas están en report/pos_receipt_templates.xml.
"""
from odoo import fields, models

NCF_TYPE_NAMES = {
    'B01': 'Crédito Fiscal',
    'B02': 'Consumidor Final',
    'B03': 'Nota de Débito',
    'B04': 'Nota de Crédito',
    'B14': 'Régimen Especial',
    'B15': 'Gubernamental',
}
NCF_TITLES = {'B03': 'NOTA DE DÉBITO', 'B04': 'NOTA DE CRÉDITO'}


class PosOrder(models.Model):
    _inherit = 'pos.order'

    def order_receipt_generate_data(self, basic_receipt=False):
        data = super().order_receipt_generate_data(basic_receipt)
        data['l10n_do'] = False
        if self.company_id.country_id.code != 'DO':
            return data
        data['l10n_do'] = self._l10n_do_receipt_data(data)
        # "Need an invoice?" (QR del portal de Odoo) no va en el ticket en RD:
        # el comprobante es el NCF o el e-CF, con su propio QR.
        data['conditions']['use_self_invoicing'] = False
        self._l10n_do_receipt_tax_names(data)
        self._l10n_do_receipt_refund_payments(data)
        return data

    def _l10n_do_receipt_data(self, data):
        company = self.company_id
        issue_date = ''
        if self.date_order:
            shop = self.with_context(tz=self._order_receipt_tz())
            issue_date = fields.Datetime.context_timestamp(shop, self.date_order).strftime('%d-%m-%Y')
        number = self.l10n_do_ncf_number or ''
        ncf_type = self.l10n_do_ncf_type or ''
        return {
            'logo': (self.config_id.l10n_do_company_has_logo and data['image']['logo']) or False,
            'company_name': company.name,
            'company_vat': company.vat or False,
            'company_street': company.street or False,
            'locality': ', '.join(filter(None, [company.city, company.state_id.name])) or False,
            'issue_date': issue_date,
            'ncf_number': number or False,
            'ncf_title': NCF_TITLES.get(ncf_type, 'COMPROBANTE FISCAL'),
            'ncf_type_name': NCF_TYPE_NAMES.get(ncf_type, ncf_type) or False,
            'ncf_origin': self.l10n_do_ncf_origin or False,
            'partner_name': self.partner_id.name or False,
            'partner_vat': self.partner_id.vat or False,
            'ecf': False,
            'paper_fallback': False,
        }

    def _l10n_do_receipt_tax_names(self, data):
        """Etiqueta de cada grupo: el nombre de sus impuestos ("ITBIS 18%"), no
        el del grupo, que en algunas bases viene del plan genérico."""
        subtotals = self._get_order_tax_totals()['subtotals']
        groups = subtotals[0]['tax_groups'] if subtotals else []
        for group, line in zip(groups, data['extra_data']['prices']['taxes']):
            taxes = self.env['account.tax'].browse(group.get('involved_tax_ids') or [])
            if taxes:
                line['name'] = ', '.join(tax.name or 'ITBIS %s%%' % tax.amount for tax in taxes)
                line['label'] = False

    def _l10n_do_receipt_refund_payments(self, data):
        """Devolución: "Devuelto en efectivo: 466.10", sin signo negativo."""
        lines = self.payment_ids.filtered(lambda p: not p.is_change)
        for payment, line in zip(lines, data['payments']):
            if payment.amount < 0:
                line['payment_method_data'] = {
                    'name': 'Devuelto en %s' % (payment.payment_method_id.name or '').lower()}
                currency = payment.foreign_currency_id or self.currency_id
                line['amount'] = self._order_receipt_format_currency(
                    abs(payment.amount_currency or payment.amount), currency)
