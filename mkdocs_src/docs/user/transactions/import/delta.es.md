# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — los comentarios de la comunidad son bienvenidos"

    Este plugin se construyó a partir de **archivos de exportación de ejemplo** y actualmente está en **beta**. Agradecemos recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo exportar

Exporta tu historial de transacciones como **CSV** desde Delta y súbelo en LibreFolio. Para ver el flujo de importación paso a paso, consulta la **[Guía de importación](how-to/index.md)**.

## 📝 Notas

- Creado a partir de exportaciones de ejemplo — es posible que algunos casos límite aún no estén cubiertos.
- Una comisión pagada en dinero (EUR, USD…) es una **Comisión** [enlazada](../form.md#linked-charges) a la compra, la venta, el depósito,
  el retiro o el dividendo de su fila. En un intercambio de una moneda por otra, o en una transferencia de monedas, sigue siendo una **Comisión**
  propia, no enlazada. Una comisión pagada en una moneda se importa como un **Ajuste** que descuenta esa moneda.
- Un intercambio de una moneda por otra se importa como un único **Ajuste** sobre la moneda comprada o vendida; la otra parte
  del intercambio **no se importa**, y un aviso te lo indica. Revisa estas filas después de la importación.
- Las filas con un modo **TRANSFER** se omiten. Las filas con una fecha, un importe o un activo no válidos, o con un modo desconocido, también se
  omiten. Cada omisión se notifica en los avisos de importación.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
