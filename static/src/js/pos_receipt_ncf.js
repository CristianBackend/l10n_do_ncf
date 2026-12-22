/** @odoo-module */
/**
 * Datos fiscales del ticket en República Dominicana (Odoo 20). Es el espejo en
 * el navegador de models/pos_receipt.py; las plantillas están en
 * report/pos_receipt_templates.xml.
 */
import { GeneratePrinterData } from "@point_of_sale/app/utils/printer/generate_printer_data";
import { patch } from "@web/core/utils/patch";

const NCF_TYPE_NAMES = {
    B01: "Crédito Fiscal",
    B02: "Consumidor Final",
    B03: "Nota de Débito",
    B04: "Nota de Crédito",
    B14: "Régimen Especial",
    B15: "Gubernamental",
};
const NCF_TITLES = { B03: "NOTA DE DÉBITO", B04: "NOTA DE CRÉDITO" };

patch(GeneratePrinterData.prototype, {
    generateReceiptData() {
        const data = super.generateReceiptData(...arguments);
        data.l10n_do = false;
        if (this.company?.country_id?.code !== "DO") {
            return data;
        }
        data.l10n_do = this.l10nDoReceiptData(data);
        // "Need an invoice?" (QR del portal de Odoo) no va en el ticket en RD.
        data.conditions.use_self_invoicing = false;
        this.l10nDoReceiptTaxNames(data);
        this.l10nDoReceiptRefundPayments(data);
        return data;
    },

    l10nDoReceiptData(data) {
        const company = this.company;
        const order = this.order;
        const date = order.date_order;
        const issueDate = !date
            ? ""
            : typeof date.toFormat === "function"
            ? date.toFormat("dd-MM-yyyy")
            : String(date).slice(0, 10).split("-").reverse().join("-");
        const number = order.l10n_do_ncf_number || "";
        const type = order.l10n_do_ncf_type || "";
        return {
            logo: (this.config.l10n_do_company_has_logo && data.image.logo) || false,
            company_name: company.name,
            company_vat: company.vat || false,
            company_street: company.street || false,
            locality: [company.city, company.state_id?.name].filter(Boolean).join(", ") || false,
            issue_date: issueDate,
            ncf_number: number || false,
            ncf_title: NCF_TITLES[type] || "COMPROBANTE FISCAL",
            ncf_type_name: NCF_TYPE_NAMES[type] || type || false,
            ncf_origin: order.l10n_do_ncf_origin || false,
            partner_name: order.partner_id?.name || false,
            partner_vat: order.partner_id?.vat || false,
            ecf: false,
            paper_fallback: false,
        };
    },

    /** Nombre de los impuestos ("ITBIS 18%") en lugar del nombre del grupo. */
    l10nDoReceiptTaxNames(data) {
        const groups = this.order._constructPriceData().taxDetails.subtotals[0]?.tax_groups || [];
        (data.extra_data.prices.taxes || []).forEach((line, index) => {
            const names = (groups[index]?.involved_tax_ids || [])
                .map((id) => this.models["account.tax"].get(id))
                .filter(Boolean)
                .map((tax) => tax.name || `ITBIS ${tax.amount}%`);
            if (names.length) {
                line.name = names.join(", ");
                line.label = false;
            }
        });
    },

    /** Devolución: "Devuelto en efectivo: 466.10", sin signo negativo. */
    l10nDoReceiptRefundPayments(data) {
        const lines = this.order.payment_ids.filter((line) => !line.is_change);
        lines.forEach((payment, index) => {
            const amount = payment.amount_currency || payment.amount;
            if (payment.amount < 0 && data.payments[index]) {
                const method = (payment.payment_method_id?.name || "").toLowerCase();
                data.payments[index].payment_method_data = { name: `Devuelto en ${method}` };
                data.payments[index].amount = this.formatCurrency(Math.abs(amount), payment.currency);
            }
        });
    },
});
