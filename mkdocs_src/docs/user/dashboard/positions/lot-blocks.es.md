# 🧩 Análisis de lotes — los cinco bloques

El panel [Análisis de lotes](lots.md) muestra los lotes de una posición en cinco bloques. Comparten una misma selección y un mismo filtro **Abiertos / Cerrados**.

---

## 💹 1. PMC / Precio de mercado

¿Cómo se compara el precio con lo que pagaste y en qué situación está cada lote?

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="El gráfico PMC / Precio de mercado: la línea del precio de mercado, una línea de PMC por bróker con la línea discontinua Combinada, y una burbuja por lote entre los marcadores de transacciones" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Precio de mercado**: se muestra discontinuo donde LibreFolio lo estima a partir de tu última operación →
  [Cadena de precios de valoración](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **PMC**: una línea por bróker y una línea discontinua **Combinada** cuando el activo está en varios brókers →
  [Precio medio de compra (PMC)](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Burbujas**: una por lote en posición larga, en su rentabilidad total, entre los marcadores de tus transacciones y pagos

**Cómo leerlo**

- **Abs / %** muestra los precios o su variación desde el primer punto; **Auto / Desde 0** establece dónde empieza el eje.
- El **color de la burbuja** es el bróker de apertura; su **tamaño** es la cantidad del lote (**Abs**) o su valor de apertura
  (**%**). Un **borde discontinuo** significa valorado a coste.
- **Un hueco en una línea de PMC** es un día cuyo PMC se desconoce: no se dibuja un PMC incorrecto.
- **La línea de Precio de mercado** cubre todo el periodo: después de que vendas todo, continúa hasta la fecha de fin.

## 🕒 2. Vida y custodia del lote

¿Cuándo estuvo abierto cada lote y qué bróker lo tenía? Una **barra** por lote, coloreada según el bróker que lo tiene y con un grosor proporcional a la cantidad en custodia. Se muestra como una barra discontinua de color azul mientras está en tránsito, con un carril por bróker después de una transferencia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="El gráfico Vida y custodia del lote: una barra horizontal por lote desde la apertura hasta el cierre, coloreada según el bróker que lo tiene" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Abiertos / Cerrados** muestra solo los lotes abiertos, solo los cerrados o ambos.
- **Una barra más fina** perdió parte de su cantidad, por ejemplo por una venta parcial.
- **Haz clic** en una barra para seleccionar su lote y **haz doble clic** en ella para encontrar su fila en la tabla.

Los **marcadores de una barra** son los eventos del lote: ▲ compra, ▼ venta, ◆ transferencia, **+** ajuste de entrada, **×** ajuste de salida y │ desdoblamiento. Pasa el cursor, toca o enfoca un marcador para ver qué ocurrió, la fecha, la cantidad y el bróker.

??? info "Transferencias y eventos del mismo día en los marcadores"

    Una transferencia entre tus brókers se muestra como **Desde** y **Hasta**. Una con un bróker fuera del panel solo indica el bróker que estás consultando. Un punto en el que varios eventos coinciden el mismo día los enumera todos.

## 📋 3. Tabla de lotes

Cada lote con sus cifras, según el filtro y la selección del panel.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="La tabla unificada de lotes: una fila por lote, abierto y cerrado, con su bróker, fechas, cantidad, valores y rentabilidades" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Fecha de apertura**, **P&L total**, **Rentabilidad total**, **Anualizada**, **Valor actual**, **Cantidad abierta** y
  **Custodia**, con una fila de **Totales** →
  [Análisis de lotes FIFO](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Ingresos** cuando un lote recibió alguno, y **Comisiones**, **Impuestos**, **P&L neto** y **Rentabilidad neta** cuando un lote soporta costes
  → [Costes y métricas netas](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- Más columnas, como **Valor de apertura**, esperan detrás del icono del ojo.

**Haz clic** en una fila para seleccionarla y **haz doble clic** para encontrarla en la cronología; el color de la fila es el bróker de apertura. El menú **⋮** ofrece **Ver detalle del lote**, **Ir al lote en Gantt**, **Ir a la transacción de apertura** y **Copiar identificador del lote**, una referencia estable útil para soporte.

??? info "🎁 Recompensas agrupadas en una fila"

    Cuando dos o más lotes de un bróker se abrieron mediante
    [Recompensas](../../../financial-theory/instruments/transaction-types/reward.md), se muestran como una sola fila,
    **N recompensas**, con la primera y la última fecha y las sumas de sus cifras.

    - Haz clic en la fila para abrirla: sus lotes aparecen uno a uno, justo debajo.
    - Su casilla de verificación selecciona todos sus lotes y muestra un estado mixto cuando solo algunos están seleccionados.
    - Cada lote abierto por una Recompensa muestra una etiqueta **Recompensa** junto a su fecha.
    - Con **Recompensas en lotes**, un lote que recibió recompensas indica cuántas debajo de su fecha: haz clic para enumerarlas.

## 💰 4. Comparación de valor / rentabilidad

¿Cuánto valen los lotes seleccionados y cuánto han ganado desde su apertura? Si no hay ninguno seleccionado, el gráfico abarca todos los lotes visibles.

<div class="lf-screenshot-carousel" data-carousel="carousel-lot-comparison" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Valor" alt="El gráfico Comparación de valor / rentabilidad en modo Valor: valor residual, producto de la venta e ingresos acumulados apilados hasta el valor global, frente al valor de apertura">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Rentabilidad" alt="El gráfico Comparación de valor / rentabilidad en modo Rentabilidad: la rentabilidad total de cada lote en porcentaje desde su apertura">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-net-line" data-title="➖ Neto" alt="El gráfico Comparación de valor / rentabilidad en modo Rentabilidad para un préstamo que paga intereses con impuestos: el rendimiento agregado y, debajo, la línea discontinua Neto con lo que queda después del impuesto">
</div>

- **Valor**: **Valor residual**, **Ingresos por ventas** e **Ingresos acumulados** apilados hasta el
  **Valor global**, frente al **Valor de apertura**.
- **Rentabilidad**: el resultado desde la apertura, en dinero (**Abs**) o en porcentaje (**%**): una **Rentabilidad agregada**, más una línea
  por lote cuando comparas varios.
- **Neto**, una línea discontinua en ambas vistas: lo que queda después de comisiones e impuestos. Aparece solo cuando los
  lotes tienen alguno; pasa el cursor por encima para leer cuánto se llevaron.

!!! example "Valor global"

    Un lote abierto a 1.000 €. Vendiste la mitad por 600 €, recibiste 30 € de dividendos y el resto vale 550 €. Su
    **Valor global** es 1.180 €: los lotes ganaron 180 €.

??? info "Líneas discontinuas, interrupciones y comienzos planos"

    - **Una línea discontinua** en **Valor**, aparte de **Neto**, significa que el valor actual de un lote se estima a coste: su activo no tiene ningún precio. La línea **Neto** es entonces de puntos.
    - **Una interrupción en la línea Neto**: una comisión, un impuesto o un ingreso de esos días no tiene tipo de cambio, así que lo que queda no se conoce.
    - **Un comienzo plano**: hasta el primer precio del activo (precio de mercado, compra o venta, o el coste de una transferencia que lo incorporó), un lote se valora por lo que te costó. Un día cuyo precio no tenga tipo de cambio se deja fuera.

## 🧾 5. Detalle del lote

Toda la historia de un lote. Ábrelo con **Ver detalle del lote** (⋮) o haz clic en su celda **Custodia**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="La ventana Detalle del lote de una compra: su resumen — dirección, cantidades, precio y valor de apertura, valor actual, producto de la venta, ingresos, P&L de mercado, P&L FIFO, P&L total y rentabilidad" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Resumen**: valor de apertura y actual, producto de la venta, **P&L de mercado**, **P&L FIFO** (**P&L LIFO** en
  [LIFO](lots.md)), **P&L total** y **Rentabilidad total**; **Ingresos del activo** y **Rendimiento por ingresos** cuando el lote recibió ingresos.
- **Desglose neto**: el P&L total menos las comisiones e impuestos asignados al lote.
- **Custodia actual** e **Historial**: dónde está el lote ahora y cada evento desde su apertura. Una transferencia entre dos
  de tus brókers se muestra como dos filas, *A → En tránsito* y *En tránsito → B*.

**Ir a la transacción** abre la transacción de la fila del Historial que elijas, de forma predeterminada la de apertura. Las cantidades son las posiciones completas del bróker, como indica el ⓘ junto a ellas.

??? info "Una transferencia con un bróker fuera del panel"

    Cuenta como unidades que entran o salen. Las unidades recibidas abren un nuevo lote el día en que llegan, al coste que conlleva la transferencia. Las unidades enviadas cierran sus lotes el día en que salen, al precio de mercado de ese día, de modo que la ganancia obtenida cuenta aquí como realizada.

    El Historial etiqueta estos movimientos como **TRANSFERENCIA+** y **TRANSFERENCIA-**. Para seguir los lotes originales durante el movimiento, abre el panel con ambos brókers (sin filtro de bróker en el panel).

---

## 🔗 Relacionado

- 🔬 **[Análisis de lotes](lots.md)** — abre el panel, FIFO o LIFO, las advertencias
