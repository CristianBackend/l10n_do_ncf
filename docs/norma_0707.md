# Norma General 07-2007, art. 4 (base reducida de ITBIS)

En construcción con materiales el ITBIS (18 % o 16 %) se aplica sobre una parte
del monto (10 %), o sobre el porcentaje cobrado en un contrato de
administración. En Odoo el impuesto es un porcentaje sobre el total (1.8 %).

## Configuración

En el impuesto, grupo **Norma General 07-2007**:

- **Base reducida Norma 07-07**
- **Base gravada (%)**: 10 por defecto
- **Tasa real de ITBIS**: 18 o 16

El porcentaje del impuesto tiene que ser tasa × base (18 % × 10 % = 1.8).

Al instalar o actualizar, los impuestos de venta y compra del 1.8 % (o 1.6 %)
quedan marcados y **pendientes de confirmar**: salen en "Configuración
pendiente" del panel. El contador los revisa y quita la casilla "Pendiente de
confirmar". Si quita la marca 07-07, no se vuelve a poner. Un impuesto creado
después se marca a mano.

## e-CF

Cada línea con ese impuesto sale como dos ítems: `(Dirección técnica)`, gravado
por la base, y `(parte exenta)`, con el resto. La factura de Odoo y su PDF no
cambian. La base gravada se calcula sobre la suma de las líneas y se reparte en
centavos, para que el ITBIS cuadre con el asiento.

Ejemplo, una línea de 100,000: gravado 10,000 + ITBIS 1,800 y exento 90,000.

## 606 y 607

El ITBIS facturado es el del impuesto (1,800) y el monto es el de la línea
completa (100,000).

En compras con el ITBIS llevado al costo, la casilla 14 del 606 se sigue
completando a mano en la factura ("ITBIS llevado al costo"), como con los demás
impuestos "al costo".
