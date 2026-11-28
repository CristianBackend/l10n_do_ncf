# -*- coding: utf-8 -*-
# Migracion 19.0.4.3.0
#
# La licencia NCF vieja deja de ser un requisito. El servidor que la validaba
# esta dado de baja (su dominio ya no resuelve), asi que mientras siguiera
# siendo obligatoria una base no podia registrar un rango nuevo de la DGII,
# activarlo, ampliarlo, ni vender por punto de venta, y no habia manera de
# arreglarlo: "Validar Licencia" solo podia fallar. El control de acceso es la
# plataforma e-CF (clave de API valida y plan activo).
#
# Esta migracion NO borra datos. El modelo l10n_do_ncf.license.config y su
# tabla se quedan con todas sus filas y columnas, porque en produccion guardan
# la clave, el RNC y las fechas de la licencia que se compro. Lo unico que
# hace es retirar la interfaz que ya no lleva a ningun sitio (menu, vistas y
# accion de servidor), para que nadie abra un formulario cuyo boton de validar
# ya no puede funcionar.
#
# El propio ORM retira esos registros al actualizar, porque su fichero XML
# salio del manifest. Se hace aqui ademas por si la base fue retocada a mano
# (vistas duplicadas, datos marcados noupdate): asi la actualizacion queda
# igual en todas. Es idempotente.
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)

# Lo que vivia en views/license_config_views.xml y en views/menu_views.xml.
XMLIDS_OBSOLETOS = (
    'menu_ncf_license',
    'action_ncf_license_config_server',
    'view_ncf_license_config_form',
    'view_ncf_license_config_list',
    'view_ncf_license_config_tree',
)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Datos = env['ir.model.data']

    retirados = []
    for nombre in XMLIDS_OBSOLETOS:
        dato = Datos.search([('module', '=', 'l10n_do_ncf'), ('name', '=', nombre)])
        if not dato:
            continue
        for fila in dato:
            registro = env[fila.model].browse(fila.res_id).exists()
            if registro:
                registro.unlink()
            retirados.append(nombre)
        dato.unlink()

    quedan = env['l10n_do_ncf.license.config'].sudo().search_count([])
    _logger.info(
        'l10n_do_ncf: la licencia ya no se exige. Interfaz retirada: %s. '
        'Filas de licencia conservadas intactas: %s.',
        ', '.join(retirados) or 'nada (ya no estaba)', quedan)
