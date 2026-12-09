# 🏦 Alinear con el banco {: #align-with-the-bank }

Tu exportación de valores cubre como máximo un año, así que el conjunto no puede reconstruir lo que pasó antes. LibreFolio lo resume en un **punto de partida** al final del día anterior al primer día de la exportación; a partir de ahí, cada movimiento se importa uno a uno. La tarjeta del conjunto te indica la fecha. Si LibreFolio ya tiene ese historial, de una importación anterior o introducido a mano, la comparación no encuentra diferencias y no propone nada.

Tras la **Revisión**, **Importar N transacciones** puede abrir **Alinear con el banco**: compara lo que tendrá LibreFolio con lo que declara el banco y propone lo que cierra la diferencia: un **Depósito** o un **Retiro** que lleva el efectivo al saldo del extracto de la cuenta de efectivo, y un **Ajuste** por cada posición que demuestren tus archivos.

LibreFolio registra una operación el día en que la hiciste, mientras que el saldo del banco cambia solo cuando la operación se paga, unos días hábiles después. Por eso, cada comparación cuenta las operaciones importadas ya realizadas pero aún no pagadas en ese día, y ambos lados hablan de lo mismo.

1. Las tarjetas de la parte superior muestran cada punto: el **Punto de partida**, un punto **Después del hueco** por cada [hueco](#gaps), la [Comprobación de fin de período](#end-of-period-check). Haz clic en una para ver su comparación y solo sus correcciones; vuelve a hacer clic para verlas todas.
2. Las correcciones, etiquetadas `gap_fix`, están **seleccionadas por defecto**: desmarca las que no quieras (o usa **Seleccionar todo**, **Seleccionar visibles**, **Deseleccionar todo**) y luego haz clic en **Continuar**.
3. En el editor, introduce el **coste por acción** de cada posición marcada como *coste a introducir*: la web del banco muestra el precio medio de compra de cada posición. **Guardar todo** espera a que lo hagas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Alinear con el banco: las tarjetas Punto de partida, Después del hueco y Comprobación de fin de período encima de las correcciones propuestas etiquetadas gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El paso se abre **solo cuando hay algo que mostrar**; normalmente no ocurre tras una importación anual que se solapa con la anterior. El historial que introdujiste a mano cuenta: solo se propone la diferencia. Si la comparación con el banco falla, puedes **Continuar** sin correcciones.

## 📅 Si tu extracto de la cuenta de efectivo empieza más tarde {: #cash-statement-starts-later }

Si tu extracto de la cuenta de efectivo empieza **después** del primer día de tu exportación de valores, el punto de partida sigue cayendo en el día anterior a la exportación de valores y toma el saldo con el que empieza tu extracto de la cuenta de efectivo.

- Una operación que hiciste antes de que empiece el extracto de la cuenta de efectivo y que se pagó dentro de él se importa como de costumbre, el día en que la hiciste.
- Una operación ya pagada antes de que empiece el extracto de la cuenta de efectivo no está en el extracto de la cuenta de efectivo, así que no se puede importar una a una: un aviso la enumera y el detalle del conjunto la cuenta como *liquidada antes de que empiece el extracto de la cuenta de efectivo*. Su dinero ya está en el saldo con el que empieza el extracto de la cuenta de efectivo, por lo que acaba en el punto de partida, unos días antes del día en que la hiciste. Sus acciones también, cuando tus archivos demuestren la posición —un dividendo, por ejemplo—; de lo contrario, comprueba ese valor en la web del banco (consulta [Límites](#limits)).

Para que cada operación se importe en su propio día, exporta el extracto de la cuenta de efectivo desde el día anterior a la exportación de valores, como dice [Qué exportar](index.md#what-to-export).

## ✅ Comprobación de fin de período {: #end-of-period-check }

La última tarjeta compara tu efectivo con el saldo del extracto de la cuenta de efectivo al final del último período de valores, contando, como los demás puntos, las operaciones importadas realizadas pero aún no pagadas ese día: **Coincide** o **No coincide**. **Nunca se corrige**: tu siguiente importación trae las operaciones de los últimos días, que faltan en tu efectivo hasta entonces. Si no coincide, añade a mano el movimiento que la importación omitió (consulta el detalle del conjunto en **Analizar**).

---

## 🕳️ Huecos entre exportaciones de valores {: #gaps }

Un **hueco** es un período que ninguna exportación de valores cubre mientras el extracto de la cuenta de efectivo muestra operaciones en él: te saltaste más de un año o dejaste un hueco entre dos exportaciones de valores. Sin cantidades, esas operaciones no se pueden reconstruir:

- los depósitos, retiros, impuestos, comisiones e intereses del hueco se importan con su propia fecha;
- sus operaciones se resumen en las correcciones **Después del hueco**;
- los valores comprados o vendidos en el hueco deben comprobarse en la web del banco y corregirse a mano.

La tarjeta del conjunto te advierte de ese hueco: si el banco todavía tiene ese período, expórtalo y súbelo con los demás.

---

## ⚠️ Límites {: #limits }

- **Valores que nunca aparecen**: las posiciones solo se demuestran con un dividendo, la línea antigua de una escisión o una venta de más acciones de las que compraste (*al menos N*). Un valor que no se movió y no pagó dividendos no se puede ver: comprueba tus posiciones en la web del banco y añade a mano las que falten.
- **Capital invertido**: una corrección de posición negativa, o la línea antigua de una escisión, elimina acciones sin reducir tu capital invertido.
- **No se puede retroceder en el tiempo**: una exportación de valores anterior al historial que LibreFolio tiene del bróker no se importa; la tarjeta del conjunto lo indica.
- **Correcciones anteriores**: si un nuevo conjunto cubre la fecha de una corrección `gap_fix` importada antes, elimina esa corrección después de la importación, como pide la tarjeta; de lo contrario, el efectivo se cuenta dos veces.
