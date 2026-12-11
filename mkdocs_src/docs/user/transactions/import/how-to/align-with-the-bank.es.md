# ⚖️ Alinear con el banco {: #align-with-the-bank }

Tras la **Revisión**, **Importar N transacciones** puede abrir **Alinear con el banco**: compara lo que tendrá LibreFolio con lo que declara el banco y propone lo que cierra la diferencia: un **Depósito** o un **Retiro** que lleva el efectivo al saldo del extracto de la cuenta de efectivo, y un **Ajuste** por cada posición que demuestren tus archivos.

LibreFolio registra una operación el día en que la hiciste, mientras que el saldo del banco cambia solo cuando la operación se paga, unos días hábiles después. Por eso, cada comparación cuenta las operaciones importadas ya realizadas pero aún no pagadas en ese día, y ambos lados hablan de lo mismo.

1. Las tarjetas de la parte superior muestran cada punto: el **Punto de partida**, un punto **Después del hueco** por cada [hueco](../danske-bank/align-with-the-bank.md#gaps), la [Comprobación de fin de período](../danske-bank/align-with-the-bank.md#end-of-period-check). Haz clic en una para ver su comparación y solo sus correcciones; vuelve a hacer clic para verlas todas.
2. Las correcciones, etiquetadas `gap_fix`, están **seleccionadas por defecto**: desmarca las que no quieras (o usa **Seleccionar todo**, **Seleccionar visibles**, **Deseleccionar todo**) y luego haz clic en **Continuar**.
3. En el editor, introduce el **coste por acción** de cada posición marcada como *coste a introducir*: la web del banco muestra el precio medio de compra de cada posición. **Guardar todo** espera a que lo hagas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Alinear con el banco: las tarjetas Punto de partida, Después del hueco y Comprobación de fin de período encima de las correcciones propuestas etiquetadas gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El paso se abre **solo cuando hay algo que mostrar**; normalmente no ocurre tras una importación anual que se solapa con la anterior. El historial que introdujiste a mano cuenta: solo se propone la diferencia. Si la comparación con el banco falla, puedes **Continuar** sin correcciones.
