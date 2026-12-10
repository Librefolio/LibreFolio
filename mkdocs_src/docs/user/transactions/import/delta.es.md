# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde Delta e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Una comisión pagada en dinero (EUR, USD…) es una **Comisión** [vinculada](../form.md) a la compra, la venta, el depósito, el
  retiro o el dividendo de su fila. En un intercambio de una moneda por otra, o en una transferencia de moneda, sigue siendo una **Comisión**
  propia, sin vincular. Una comisión pagada en una moneda se importa como un **Ajuste** que quita esa moneda.
- Un intercambio de una moneda por otra se importa como un único **Ajuste** sobre la moneda comprada o vendida; la otra pata
  del intercambio **no se importa**, y un aviso te lo dice. Revisa estas filas después de la importación.
- Las filas con un sentido **TRANSFER** se omiten. También se omiten las filas con una fecha, un importe o un activo no válidos, o con un sentido
  desconocido. Cada omisión se indica en los avisos de importación.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
