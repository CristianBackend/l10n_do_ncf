# -*- coding: utf-8 -*-
"""Licencia NCF: modelo obsoleto, en pie solo por los datos ya guardados.

El modulo ya NO se controla con esta licencia. Quien da o quita el acceso es
la plataforma e-CF: clave de API valida y plan activo. El servidor que
validaba esta licencia esta dado de baja (su dominio ya no resuelve), asi que
una licencia no se puede ni validar ni renovar: dejarla como requisito era
condenar a la base a no poder registrar un rango nuevo de la DGII, activarlo,
ni vender por punto de venta.

El modelo se queda porque las bases en produccion tienen filas con la clave,
el RNC y las fechas de la licencia que se compro, y eso es historial que no
hay por que perder. Pero ya no se lee: no tiene menu ni vistas, ningun flujo
lo consulta, el panel no lo ensena y no hay cron que lo revalide.
"""
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class NCFLicenseConfig(models.Model):
    _name = 'l10n_do_ncf.license.config'
    _description = 'Licencia NCF (obsoleto)'
    _rec_name = 'license_key'

    license_key = fields.Char(string='Clave de Licencia', required=True)
    company_rnc = fields.Char(string='RNC de la Empresa', required=True)
    company_id = fields.Many2one(
        'res.company',
        string='Compania',
        required=True,
        default=lambda self: self.env.company
    )
    is_valid = fields.Boolean(string='Licencia Valida', default=False, readonly=True)
    status = fields.Selection([
        ('pending', 'Pendiente'),
        ('active', 'Activa'),
        ('grace_period', 'Periodo de Gracia'),
        ('expired', 'Expirada'),
        ('invalid', 'Invalida'),
        ('blocked', 'Bloqueada'),
    ], string='Estado', default='pending', readonly=True)
    licensed_company_name = fields.Char(string='Empresa Licenciada', readonly=True)
    days_remaining = fields.Integer(string='Dias Restantes', readonly=True)
    expiration_date = fields.Date(string='Fecha de Vencimiento', readonly=True)
    last_validation = fields.Datetime(string='Ultima Validacion', readonly=True)
    validation_message = fields.Text(string='Mensaje', readonly=True)

    @api.constrains('company_id')
    def _check_unique_company_license(self):
        for record in self:
            existing = self.search([
                ('company_id', '=', record.company_id.id),
                ('id', '!=', record.id)
            ])
            if existing:
                raise ValidationError(_('Ya existe una licencia para esta compania.'))

    @api.model
    def is_license_valid(self):
        """Obsoleto: siempre True.

        Se queda por si alguna automatizacion de una base en produccion la
        llama; la licencia ya no decide nada.
        """
        return True
