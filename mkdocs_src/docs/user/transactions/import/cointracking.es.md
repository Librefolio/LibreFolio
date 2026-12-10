# <img src="https://cointracking.info/favicon.ico" alt=""> CoinTracking

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde CoinTracking e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- El **staking en cripto** se importa como transacciones **Recompensa**: las unidades que recibiste, sin efectivo.
  El archivo no da un valor para ellas: en el espacio de trabajo masivo, **Rellenar desde el historial de precios** escribe el cierre del activo de ese
  mismo día, por unidad, en la divisa del precio. Un día sin precio guardado se deja para que lo rellenes tú; los valores
  siempre se pueden cambiar.
- Una comisión pagada en dinero (EUR, USD…) es una **Comisión** [vinculada](../form.md) a la compra, venta, depósito,
  retiro o interés de su fila. En un depósito o retiro de moneda, y en una recompensa de staking en cripto, sigue siendo una
  **Comisión** propia, sin vincular. Una comisión pagada en una moneda se importa como un **Ajuste** que quita esa moneda.
- Los **intercambios de una moneda por otra** (o de una divisa por otra) no se importan: un aviso los lista. Añádelos
  a mano.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!
