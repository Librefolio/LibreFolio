# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Beta — comentarios de la comunidad bienvenidos"

    Este plugin se creó a partir de **archivos de exportación de ejemplo** y actualmente está en **beta**. Nos alegra recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo exportar

Exporta tu historial de transacciones como **CSV** desde CoinTracking y súbelo a LibreFolio. Para ver el flujo de importación paso a paso, consulta la **[Guía de importación](how-to/index.md)**.

## 📝 Notas

- Creado a partir de exportaciones de ejemplo — es posible que algunos casos límite aún no estén cubiertos.
- **Las recompensas de staking en criptomonedas** se importan como transacciones de tipo **Recompensa**: las unidades que recibiste, sin efectivo.
  El archivo no les asigna ningún valor: en el espacio de trabajo masivo, **Rellenar desde el historial de precios** escribe el cierre del activo de
  ese mismo día, por unidad, en la moneda del precio. Un día sin precio almacenado queda para que lo completes; los valores
  siempre se pueden cambiar.
- Una comisión pagada en dinero (EUR, USD…) es una **Comisión** [vinculada](../form.md#linked-charges) a la compra, venta, depósito,
  retiro o interés de su fila. En un depósito o retiro de monedas, y en una recompensa de staking en criptomonedas, sigue siendo una
  **Comisión** propia, no vinculada. Una comisión pagada en una moneda se importa como un **Ajuste** que resta esa moneda.
- **Los intercambios de una moneda por otra** (o de una divisa por otra) no se importan: un aviso los enumera. Añádelos
  a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
