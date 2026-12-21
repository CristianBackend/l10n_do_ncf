# -*- coding: utf-8 -*-
# Migracion 19.0.4.5.0
#
# Desde esta version la retencion de una compra se declara en el 606 del mes en
# que se paga. Los meses ya presentados con la regla anterior llevan la
# retencion en el mes de la factura: se guarda la fecha de corte para no
# declararla dos veces. El 606 vence el dia 15 del mes siguiente, asi que hasta
# ese dia el mes anterior todavia no se ha presentado. La fecha se puede
# corregir en Contabilidad > Ajustes. Solo llena las vacias.
import logging
from datetime import datetime, timedelta

import pytz

_logger = logging.getLogger(__name__)


def cutoff_for(today):
    """Primer dia del primer mes cuyo 606 aun no habia vencido."""
    first = today.replace(day=1)
    if today.day <= 15:
        first = (first - timedelta(days=1)).replace(day=1)
    return first


def migrate(cr, version):
    cutoff = cutoff_for(datetime.now(pytz.timezone('America/Santo_Domingo')).date())
    cr.execute("""
        UPDATE res_company c SET l10n_do_606_retention_cutoff = %s
          FROM res_partner p JOIN res_country co ON co.id = p.country_id
         WHERE p.id = c.partner_id AND co.code = 'DO'
           AND c.l10n_do_606_retention_cutoff IS NULL
    """, (cutoff,))
    _logger.info('l10n_do_ncf: corte de retenciones del 606 = %s en %s companias', cutoff, cr.rowcount)
