/** @odoo-module */
/**
 * Modulo NCF para Punto de Venta - Odoo 20
 *
 * Portado desde la API antigua (Odoo 16/17):
 *  - El modelo ahora es PosOrder en @point_of_sale/app/models/pos_order
 *    (antes: Order en @point_of_sale/app/models/order, que ya no existe).
 *  - init_from_JSON / export_as_JSON fueron eliminados en Odoo 18+.
 *  - get_partner() -> getPartner()
 *
 * Ademas asigna el cliente por defecto configurado en el POS
 * (l10n_do_pos_default_partner_id en pos.config).
 */
import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    setup(vals) {
        super.setup(...arguments);

        // Cliente por defecto: solo si la orden aun no tiene uno.
        // Nota: setPartner() de Odoo 19 marca automaticamente "Factura"
        // cuando el partner tiene is_company = true.
        try {
            const config = this.config || this.session?.config;
            const defaultPartner = config?.l10n_do_pos_default_partner_id;
            if (defaultPartner && !this.getPartner()) {
                this.setPartner(defaultPartner);
                
                this.setToInvoice(true);
            }
        } catch (e) {
            console.warn("NCF: no se pudo asignar el cliente por defecto", e);
        }
    },
});
