# <img src="https://www.google.com/s2/favicons?domain=delta.app&amp;sz=64" alt=""> Delta

!!! warning "Beta — los comentarios de la comunidad son bienvenidos"

    Este plugin se construyó a partir de **archivos de exportación de ejemplo** y actualmente está en **beta**. Agradecemos recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo exportar

Exporta tu historial de transacciones como **CSV** desde Delta y súbelo en LibreFolio. Para ver el flujo de importación paso a paso, consulta la **[Guía de importación](how-to/index.md)**.

## 📝 Notas

- Creado a partir de exportaciones de ejemplo — es posible que algunos casos límite aún no estén cubiertos.
- Una comisión pagada en dinero (EUR, USD…) es una **Comisión** [enlazada](../form.md#linked-charges) a la compra, la venta, el depósito,
  el retiro o el dividendo de su fila. En un depósito o un retiro de una moneda, sigue siendo una **Comisión**
  propia, no enlazada. Una comisión pagada en una moneda se importa como un **Ajuste** que descuenta esa moneda.
- Un intercambio de una moneda por otra **no se importa**, junto con su comisión: LibreFolio no puede reunir sus dos partes
  en moneda en una sola operación. Aparece en un aviso con un enlace para abrir una incidencia en GitHub; añádelo a mano si lo necesitas.
- Tampoco se importan las filas con un modo **TRANSFER**, las filas con una fecha, un importe o un activo no válidos ni las filas con un modo
  desconocido: aparecen en el mismo tipo de aviso.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
