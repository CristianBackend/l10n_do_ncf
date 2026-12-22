# Migracion 19.0.4.6.0
#
# Marca los impuestos existentes de "18 % sobre el 10 %" como base reducida
# Norma 07-07 (pendientes de confirmar por el contador): sin la marca, el e-CF
# sigue rechazando esas facturas.
from odoo import SUPERUSER_ID, api

from odoo.addons.l10n_do_ncf.models.l10n_do_autoconfig import (
    autoconfigure_norma_0707, is_dominican)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for company in env['res.company'].search([]).filtered(is_dominican):
        autoconfigure_norma_0707(env, company)
