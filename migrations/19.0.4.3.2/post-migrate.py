# -*- coding: utf-8 -*-
# Migracion 19.0.4.3.2
#
# Un mes puede mezclar facturas registradas con la version vieja del modulo
# (sin tipo de ingreso) y con la nueva (que lo exige). Las facturas de venta ya
# confirmadas con el campo vacio reciben 01, el valor con que el 607 siempre las
# reporto y la DGII ya acepto, y quedan marcadas para que el asistente del 607
# las liste en "Revisar" hasta que alguien las edite.
#
# Solo toca facturas de venta con NCF, sin tipo de ingreso, confirmadas. Es
# idempotente: lo que ya tiene valor no se toca.
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_name = 'account_move' AND column_name = 'l10n_do_income_type_auto'
    """)
    if not cr.fetchone():
        cr.execute("ALTER TABLE account_move ADD COLUMN l10n_do_income_type_auto boolean")
    cr.execute("""
        UPDATE account_move
           SET l10n_do_ecf_income_type = '1', l10n_do_income_type_auto = TRUE
         WHERE move_type = 'out_invoice'
           AND state = 'posted'
           AND (l10n_do_ecf_income_type IS NULL OR l10n_do_ecf_income_type = '')
           AND l10n_do_ncf_number IS NOT NULL AND l10n_do_ncf_number != ''
    """)
    _logger.info('l10n_do_ncf: tipo de ingreso 01 por defecto en %s facturas de venta', cr.rowcount)
