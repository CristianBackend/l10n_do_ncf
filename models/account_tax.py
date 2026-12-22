# -*- coding: utf-8 -*-
from odoo import models, fields, api, tools, _
from odoo.exceptions import ValidationError

class AccountTax(models.Model):
    _inherit = 'account.tax'

    dgii_606_bucket = fields.Selection([
        ('itbis_retenido', 'ITBIS Retenido (606 col 12)'),
        ('itbis_percibido', 'ITBIS Percibido (606 col 16)'),
        ('isr_retenido', 'ISR Retenido (606 col 18)'),
        ('isr_percibido', 'ISR Percibido (606 col 19)'),
    ], string='Columna DGII 606')

    dgii_retention_type = fields.Selection([
        ('itbis', 'ITBIS'),
        ('isr', 'ISR'),
    ], string='Tipo Retención DGII')

    is_dgii_retention = fields.Boolean(
        string='Es Retención DGII',
        compute='_compute_is_dgii_retention',
        store=True
    )

    # En qué casilla del 606/607 va este impuesto (Norma General 07-2018,
    # Anexos A y B: ITBIS, ISC, otros impuestos/tasas y propina legal van
    # separados). Un impuesto sin clase cuyo porcentaje es 18 o 16 se toma
    # como ITBIS (las dos tasas del ITBIS); cualquier otro sin clase queda
    # pendiente en el reporte.
    # Casilla 17 del 606 (Norma General 07-2018, Anexo A): tipo de retención
    # en ISR. Lo asigna el contador. En Odoo 16 la configuración automática no
    # lo deduce nunca: el plan l10n_do de 16 no trae las plantillas de
    # honorarios y alquileres que la 19 podía clasificar sin ambigüedad
    # (ret_15_income_person / ret_15_income_rent), y no se inventa el tipo a
    # partir de otra tasa. Lo que falta sale en la tarjeta "Configuración
    # pendiente" del Panel (grupo taxes_isr_type).
    dgii_isr_retention_type = fields.Selection([
        ('01', '01 - Alquileres'),
        ('02', '02 - Honorarios por servicios'),
        ('03', '03 - Otras rentas'),
        ('04', '04 - Otras rentas (rentas presuntas)'),
        ('05', '05 - Intereses pagados a personas jurídicas residentes'),
        ('06', '06 - Intereses pagados a personas físicas residentes'),
        ('07', '07 - Retención por proveedores del Estado'),
        ('08', '08 - Juegos telefónicos de pronósticos'),
    ], string='Tipo de retención ISR (606)',
        help='Casilla 17 del 606 para las facturas que llevan este impuesto de retención de ISR.')

    dgii_tax_kind = fields.Selection([
        ('itbis', 'ITBIS'),
        ('isc', 'Impuesto Selectivo al Consumo'),
        ('other', 'Otros impuestos / tasas'),
        ('tip', 'Propina legal'),
    ], string='Clase DGII')

    dgii_itbis_zero_type = fields.Selection([
        ('zero_rated', 'ITBIS 0 % (gravado a tasa cero)'),
        ('exempt', 'Exento de ITBIS'),
    ], string='Tipo ITBIS 0 %',
       help='Solo aplica a impuestos con tasa 0 %. Distingue una operación '
            'gravada a tasa cero de una exenta: en el e-CF son indicadores '
            'de facturación distintos (3 = ITBIS 0 %, 4 = Exento).')

    # Norma General 07-2007, art. 4 (construcción con materiales): el ITBIS se
    # aplica solo sobre una parte del monto (dirección técnica, o el porcentaje
    # cobrado en un contrato de administración). En Odoo el impuesto es un
    # porcentaje sobre el total (18 % sobre el 10 % = 1.8 %); en el e-CF cada
    # línea sale como dos ítems, gravado y exento. Se marca aquí de forma
    # explícita: nunca se deduce del porcentaje al emitir.
    l10n_do_norma_0707 = fields.Boolean(
        string='Base reducida Norma 07-07',
        help='El ITBIS se calcula sobre una parte del monto (Norma General 07-2007, '
             'art. 4). En el e-CF cada línea con este impuesto sale como un ítem '
             'gravado y otro exento.')
    l10n_do_0707_base = fields.Float(
        string='Base gravada (%)', default=10.0,
        help='Parte del monto de la línea que lleva ITBIS.')
    l10n_do_0707_rate = fields.Selection(
        [('18', '18 %'), ('16', '16 %')], string='Tasa real de ITBIS', default='18')
    l10n_do_0707_pending = fields.Boolean(
        string='Pendiente de confirmar',
        help='Lo marcó la configuración automática. El contador debe revisarlo y '
             'quitar esta casilla.')
    # La configuración automática marca cada impuesto una sola vez: si el
    # contador le quita la marca, no vuelve a ponerla.
    l10n_do_0707_detected = fields.Boolean(copy=False)

    @api.constrains('l10n_do_norma_0707', 'l10n_do_0707_base', 'l10n_do_0707_rate',
                    'amount', 'amount_type')
    def _check_l10n_do_norma_0707(self):
        for tax in self.filtered('l10n_do_norma_0707'):
            if tax.amount_type != 'percent':
                raise ValidationError(_(
                    'El impuesto "%s" con base reducida Norma 07-07 debe ser un porcentaje.',
                    tax.name))
            if not 0 < tax.l10n_do_0707_base < 100 or not tax.l10n_do_0707_rate:
                raise ValidationError(_(
                    'El impuesto "%s" necesita una base gravada entre 0 y 100 %% y la tasa '
                    'real de ITBIS (18 o 16).', tax.name))
            expected = int(tax.l10n_do_0707_rate) * tax.l10n_do_0707_base / 100.0
            if tools.float_compare(tax.amount, expected, precision_digits=4) != 0:
                raise ValidationError(_(
                    'El impuesto "%(name)s" es del %(amount)s %%, pero el %(rate)s %% sobre el '
                    '%(base)s %% del monto es %(expected)s %%. Deben coincidir para que el e-CF '
                    'cuadre con la factura.', name=tax.name, amount=tax.amount,
                    rate=tax.l10n_do_0707_rate, base=round(tax.l10n_do_0707_base, 4),
                    expected=round(expected, 4)))

    @api.onchange('l10n_do_norma_0707')
    def _onchange_l10n_do_norma_0707(self):
        if not self.l10n_do_norma_0707:
            self.l10n_do_0707_pending = False
            return
        self.dgii_tax_kind = 'itbis'
        if not self.l10n_do_0707_base:
            self.l10n_do_0707_base = 10.0
        if not self.l10n_do_0707_rate:
            self.l10n_do_0707_rate = '18'

    def _l10n_do_retention_kind(self):
        """'itbis' o 'isr' de un impuesto de retención (o False)."""
        self.ensure_one()
        if self.dgii_retention_type:
            return self.dgii_retention_type
        bucket = self.dgii_606_bucket or ''
        return bucket.split('_')[0] if bucket else False

    def _l10n_do_retention_bucket(self):
        """Columna del 606 de un impuesto de retención (o False si no tiene tipo)."""
        self.ensure_one()
        if self.dgii_606_bucket:
            return self.dgii_606_bucket
        return {'itbis': 'itbis_retenido', 'isr': 'isr_retenido'}.get(self.dgii_retention_type, False)

    @api.depends('amount', 'dgii_606_bucket')
    def _compute_is_dgii_retention(self):
        for tax in self:
            tax.is_dgii_retention = tax.amount < 0 and tax.dgii_606_bucket
