# Port a Odoo 20 (rama `20.0`, desde `19.0`)

Versión `20.0.4.5.3`. La lógica fiscal es la de la 19. Probado en la imagen
oficial `odoo:20` (20.0-20261215) sobre PostgreSQL 16, con `l10n_do` 20
Community. No hay scripts de migración de 19 a 20: el port es para
instalaciones limpias. Las carpetas `migrations/19.0.*` no se ejecutan.

## Cambios por Odoo 20

### Seguridad y ORM
| Cambio en Odoo 20 | Qué se hizo |
| --- | --- |
| `ir.model.access` e `ir.rule` se unen en `ir.access` | `security/ir.access.csv`. Las dos reglas multicompañía (secuencias NCF y licencia) son filas sin grupo (restricciones). |
| `ir.config_parameter.get_param` eliminado | `get_str` |
| Los campos Binary no aceptan `bytes` | El TXT de la DGII se guarda con `BinaryBytes` |
| `_rec_names_search` debe ser tupla | `account.move` |
| `toggle_active` eliminado | En el tipo de NCF, cinta "Archivado" |
| `pos.payment.method.is_cash_count` eliminado | `type == 'cash'` (Registro Único) |
| `_post_load_demo_data` recibe el código del plan | `models/chart_template.py` |
| `view_mode` con `tree` falla al abrir la acción | `list` en cinco acciones (Tasas BC, Auditoría, Validaciones DGII, Facturas y Compras con NCF). La 19.0 tiene el mismo texto. |

### Choques con `l10n_do` 20
| Cambio | Qué se hizo |
| --- | --- |
| `l10n_do` añade `account.move.l10n_do_purchase_type` (otros valores) | Nuestro campo pasa a `l10n_do_ncf_purchase_type` |
| `is_company` es calculado: cualquier contacto con documento es empresa | En RD, con cédula (11 dígitos) es persona. El campo sigue editable. |
| Grupo de impuestos `ITBIS` dividido por tasa | El ITBIS 0 % de exportación usa el grupo `ITBIS 0%` |
| Impuestos nuevos en la plantilla (16 % y 0 % ventas, retenciones en ventas, 100 % no formal) | Clasificados en `l10n_do_autoconfig.py` |
| La plantilla ya trae "0% ITBIS" de ventas | Se marca tasa cero, así que no se crea "ITBIS 0% Exportación" en compañías nuevas |

### Tasa de cambio
Odoo 20 toma la última tasa **anterior** a la fecha: la tasa fechada el día D
aplica desde D+1. Para compañías dominicanas se consulta D+1
(`_get_invoice_currency_rate_date`), así la factura usa la tasa de su día,
como en la 19. Solo afecta a facturas; pagos y otros documentos siguen el
criterio de Odoo 20.

### Punto de venta
El ticket ya no es una plantilla OWL: es QWeb (`point_of_sale.pos_order_receipt`)
que se pinta en el navegador y en el servidor.

- `report/pos_receipt_templates.xml`: herencia de la cabecera, el cuerpo y el pie.
- `models/pos_receipt.py` y `static/src/js/pos_receipt_ncf.js`: mismos datos
  (`l10n_do`) en servidor y caja. **Un cambio en uno se hace en el otro.**
- El logo sale solo si la compañía tiene uno propio (`uses_default_logo`).
- `static/src/js/pos_ncf_order.js`: sin `export_for_printing`.
- La caja manda `''` en campos vacíos; `_process_order` descarta el número y el
  tipo de NCF vacíos (si no, ninguna venta se cerraba).
- El ticket muestra además las líneas propias de Odoo 20 (precio por unidad,
  "Base", "Total Items").

### Interfaz (OWL 3)
`proxy` en lugar de `useState`, `t-model.proxy`, `this.` en las plantillas,
`t-out`, iconos Material Symbols (`<i class="oi" data-icon="...">`).

### Vistas
`product.template`: el grupo `properties` ahora es `accounting`.

## Convivencia con módulos de Odoo

`l10n_do_reports` y `l10n_do_edi` son Enterprise: su código no estaba
disponible y **no se probó con ellos instalados**.

- `l10n_do_ecf_newplain` declara `excludes: ['l10n_do_edi']`.
- Los reportes de `l10n_do_reports` no leen nuestro NCF: `l10n_do` usa la
  referencia (`ref`) o sus propios tipos de documento. Los 606/607/608/609 de
  este módulo son los del menú DGII.
- En la factura de proveedor conviven el "tipo de compra" de `l10n_do` y el
  nuestro. El 606 usa el nuestro.

Comprobación recomendada en Odoo.sh, después de instalar (`odoo-bin shell`):

```python
ours = {'l10n_do_ncf', 'l10n_do_ecf_newplain'}
for f in env['ir.model.fields'].search([('name', 'like', 'l10n_do')]):
    mods = set((f.modules or '').split(', '))
    if mods & ours and mods - ours:
        print(f.model, f.name, f.modules)
```

Lo que salga es un campo que definimos nosotros y otro módulo a la vez.
