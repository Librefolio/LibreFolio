# <img src="https://bitvavo.com/favicon-32x32.png?v=7ba51b544a17c10de8defa086df79917" alt=""> Bitvavo

!!! warning "Beta — comentarios bienvenidos"

    Este plugin se ha escrito a partir de los **archivos de ejemplo** y actualmente está en **beta**. Estaremos encantados de recibir cualquier informe para mejorarlo o para actualizar la documentación sobre cómo obtener la exportación.

## 📥 Cómo Exportar

Exporta tu historial de transacciones en formato **CSV** desde Bitvavo e impórtalo en LibreFolio. Para el proceso guiado paso a paso, consulta la **[Guía de Importación](how-to/index.md)**.

## 📝 Notas

- Escrito a partir de los archivos de ejemplo — puede que algunos casos límite aún no estén cubiertos.
- Las **recompensas de staking** (estado `Distributed`) se importan como transacciones **Recompensa**: las unidades que recibiste, sin efectivo.
  El archivo no da ningún valor para ellas: en el espacio de trabajo masivo, **Rellenar desde el historial de precios** escribe el cierre del activo
  ese mismo día, por unidad, en la moneda del precio. Un día sin precio guardado queda para que lo rellenes tú; los valores
  siempre se pueden cambiar.
- ¿Has encontrado un problema o quieres documentar los pasos de exportación? [Abre un informe](../../../community/contribute.md) — ¡las contribuciones son bienvenidas!

## ⚠️ Límites {: #limits }

- **Una comisión en euros cuenta dos veces.** El importe de una compra o una venta (`Received / Paid Amount`) ya incluye la comisión, y la comisión (`Fee amount`) también se importa como una fila **Comisión** independiente. Hasta que LibreFolio vincule las dos, tu efectivo queda por debajo del de Bitvavo en la suma de esas comisiones. Tras la importación, elimina las filas **Comisión**, o quita la comisión del importe de cada operación y consérvala, [vinculada a la operación](../form.md).
