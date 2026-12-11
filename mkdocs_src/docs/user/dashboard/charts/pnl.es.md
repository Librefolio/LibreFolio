# 💰 P&L — el dinero que has ganado {: #pnl-mode }

**P&L** representa tu **P&L total** (NAV menos capital depositado): cuánto dinero ha ganado realmente la cartera desde su inicio. Hacer zoom no reinicia el conteo en cero.

Un segundo interruptor, en la esquina superior izquierda del gráfico, elige cómo dibujarlo (solo iconos en un gráfico estrecho):

| Vista | Qué dibuja | La pregunta que responde |
|------|---------------|------------------------|
| **Línea** | P&L acumulado como una sola línea | ¿Cómo ha evolucionado mi resultado a lo largo del tiempo? |
| **Velas** | Una vela por periodo, de un día a un año | ¿Qué amplitud tuvo el movimiento dentro de cada periodo? |
| **Ingresos** | Barras del efectivo que realmente se movió | ¿De dónde vino el dinero y cuánto me costó? |

## Línea — P&L acumulado {: #pnl-line }

- La línea es **verde por encima de cero y roja por debajo**.
- Una **línea gris discontinua** marca el P&L del primer día de la vista: la brecha hasta ella es lo que has ganado o perdido desde el borde izquierdo.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Línea: la línea del P&L total en verde, la línea gris discontinua en el P&L del primer día de la vista y una línea discontinua por bróker">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Línea: la línea del P&L total en verde, la línea gris discontinua en el P&L del primer día de la vista y una línea discontinua por bróker">
  </div>
</div>

**Líneas por bróker.** Con dos o más brókeres en el ámbito, cada bróker recibe una línea discontinua y una fila en la información emergente con su parte del total; las partes suman el total cada día. La línea de un bróker es el P&L generado mientras el valor estuvo en ese bróker: mover dinero o valores entre dos de tus brókeres no es ni una ganancia ni una pérdida, así que ninguna línea da un salto cuando llega una transferencia.

- **En tránsito** — hasta que llega la transferencia, el valor y sus movimientos de precio o de tipo de cambio permanecen con el bróker del que salió.
- **Porcentajes de propiedad distintos** — cuando los dos brókeres tienen distintos [porcentajes de propiedad](../../brokers/sharing.md), la línea receptora mantiene un escalón el día de la llegada: el mismo escalón que muestra el total.
- **Sin valor el día de la llegada** — si falta un tipo de cambio, o el valor aún no tiene precio y no se registró ningún coste en su llegada, el salto se mantiene: no se adivina nada. Un valor sin precio alguno se mueve al coste que el bróker receptor registra para él, el valor que LibreFolio le da allí; si parte de lo que ese bróker pagó por el activo ya era desconocida, su propia línea asume la brecha.
- **Brókeres fuera de la vista** — en la página de un bróker, o con el filtro de bróker activado, los valores enviados a un bróker fuera de la vista o recibidos de él cuentan como capital a su valor de mercado de ese día —a su coste si no tienen precio alguno—, no como una ganancia o una pérdida; el dinero cuenta como un depósito o un retiro. Cuando se elimina el otro bróker de una transferencia, la mitad que queda ya no es una transferencia: los valores pasan a ser un ajuste, contado como capital a su coste en lugar de a su valor de mercado, y el dinero, un depósito o un retiro (consulta [Editar o eliminar un bróker](../../brokers/index.md)). Solo los valores enviados cuyo coste medio necesita un tipo de cambio que falta siguen siendo una transferencia, contada a valor de mercado.

Con un solo bróker, o en la página de un bróker, solo se dibuja el total.

🔗 **Teoría**: [Transferencias internas en las líneas por bróker](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/broker-lines.md#internal-transfers-broker-lines)

## Velas — el movimiento dentro del periodo {: #pnl-candles }

Cada periodo del [ancho que elijas](#pnl-width) se convierte en una **vela** formada por valores de P&L, no de precios. Su **cierre** es exactamente el P&L total que muestra **Línea** para ese día.

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Velas en 3D: las velas sintéticas de P&L, los botones de ancho de 3D a 6M en la esquina superior derecha del gráfico, las etiquetas de periodo en el eje y el texto Sintético bajo el gráfico">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Velas en 3D: las velas sintéticas de P&L, los botones de ancho de 3D a 6M en la esquina superior derecha del gráfico, las etiquetas de periodo en el eje y el texto Sintético bajo el gráfico">
  </div>
</div>

!!! warning "Los máximos y mínimos son hipotéticos"

    Los extremos superior e inferior de una vela suman el máximo y el mínimo diarios propios de cada activo, que no se alcanzaron en el mismo momento: ese estado de la cartera puede que nunca haya existido, como indica el texto bajo el gráfico (*Sintético: los máximos y mínimos entre activos son hipotéticos y no simultáneos*). Léelos como hasta dónde *podría* haberse movido la cartera.

Además, ten en cuenta:

- **Sin volumen** — el P&L de una cartera no tiene volumen negociado.
- **Cuerpos finos, mechas largas** — la apertura y el cierre suelen estar cerca mientras el rango sumado es amplio.
- **Huecos** — un día en el que un activo en cartera no se pudo valorar no tiene vela, en lugar de una vela adivinada.

La información emergente indica el periodo, **Apertura**, **Cierre**, **Máximo** y **Mínimo**, además de una fila por bróker cuando hay dos o más en el ámbito.

## Ingresos — el efectivo que realmente se movió {: #pnl-income }

**Ingresos** deja a un lado las valoraciones y representa tus flujos de efectivo reales. Cada barra es la **suma** de los flujos de su periodo, en hasta tres columnas:

| Columna | Barras | Qué representa |
|--------|------|--------------------|
| Ingresos y costes | **Dividendo** · **Interés** por encima de cero, **Comisiones e impuestos** por debajo | Lo que la cartera te pagó y lo que te costó la actividad |
| Depósitos | **Depósito** | Dinero nuevo que aportaste (los retiros no se dibujan) |
| Compras | **Coste de compra**, en dos zonas: **Capital nuevo** abajo, **Reinvertido** arriba | Lo que gastaste en compras, dividido según de dónde vino el dinero |

<div class="lf-screenshot-carousel" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Ingresos en 1M: grupos mensuales de barras de Interés, Comisiones e impuestos por debajo de cero, Depósito y Coste de compra">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Ingresos en 1M: grupos mensuales de barras de Interés, Comisiones e impuestos por debajo de cero, Depósito y Coste de compra">
  </div>
</div>

Cómo leerlo:

- **Capital nuevo o reinvertido.** Una compra gasta primero los rendimientos que ya se mantenían como efectivo en ese bróker (**Reinvertido**, en verde como en **Abs**); el resto es **Capital nuevo** (azul). El dinero movido hacia o desde un bróker fuera de la vista modifica ese efectivo como lo haría un depósito o un retiro, como en **Abs** más arriba. Las ventas nunca se dibujan.
- **Los signos se conservan.** Una corrección negativa sobre un dividendo pasado reduce la barra de dividendo; las comisiones e impuestos se mantienen por debajo de cero.
- **Coincide con los KPI.** Para las mismas fechas y brókeres, **Dividendo**, **Interés** y **Recompensa** coinciden exactamente con la fila **Ingresos** de la [tarjeta de P&L período](../kpi-cards.md#card-1-period-pl).
- **Una sola entrada de leyenda.** Ambas zonas de compra se llaman **Coste de compra**: un clic oculta las dos, y también el área **Abs** del mismo nombre.
- **Tipos de cambio que faltan.** Un importe que no se puede convertir en su fecha se omite, no se cuenta como cero; el [banner de calidad de datos](../index.md#data-quality-banner) lo notifica.

!!! warning "Las barras de compra no son el KPI de Coste de compra"

    Las barras son un **flujo**: lo que gastaste en compras en cada periodo. La fila **Coste de compra** de la [tarjeta de Patrimonio neto](../kpi-cards.md#card-3-net-worth) es un **nivel**: lo que te costaron las posiciones que aún mantienes en la fecha final. Las ventas y las compras anteriores cuentan en el KPI pero no tienen barra.

## Ancho de vela — de 1D a 1Y {: #pnl-width }

En **Velas** e **Ingresos**, los botones de la esquina superior derecha del gráfico, de **1D** a **1Y**, establecen cuánto tiempo cubre una vela, o un grupo de barras. El gráfico sigue mostrando todo el rango, y el zoom nunca cambia el ancho.

- **Periodos de calendario.** **1W** va de lunes a domingo, **1M** es un mes natural, **3M** un trimestre, **6M** un semestre y **1Y** un año; **3D** y **2W** son bloques fijos de días.
- **Etiquetas del eje.** Cada etiqueta nombra el inicio de su periodo, incluso uno que el rango cubra solo en parte; los meses y años aparecen solo donde cambian, y las etiquetas apiñadas se inclinan o se espacian.
- **Solo se ofrecen los anchos que caben** en el gráfico y en el rango; **Ingresos** empieza en **1W**.
- **Dónde empieza.** **Velas** toma el ancho más fino disponible; **Ingresos** se abre en **1M**, o en el ancho más cercano disponible, cada vez que entras en ella. Recargar la página restablece el ancho.
- **Los periodos parciales aparecen atenuados.** Un periodo en el que el rango empieza a mitad, o un último periodo cortado por un rango que acaba en el pasado, se dibuja atenuado, y su información emergente indica *Parcial: N de M días*. En caso contrario, el periodo en curso se dibuja entero, con *En curso: N de M días*.

---

## 🔗 Relacionado

- 💰 **[Tarjetas de KPI](../kpi-cards.md)** — Patrimonio neto, P&L período, Rentabilidades
- 💼 **[NAV / Patrimonio neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Funcionamiento interno de los gráficos](../../../developer/frontend/components/charts/index.md)** — para desarrolladores: cómo se construyen estos gráficos

---

*[⬅️ Volver al resumen del panel](../index.md)*
