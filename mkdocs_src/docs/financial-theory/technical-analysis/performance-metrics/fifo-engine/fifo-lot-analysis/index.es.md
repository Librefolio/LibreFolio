# 🔬 Análisis de lotes FIFO

El análisis de lotes FIFO es el complemento **por lote** del [Precio Medio de Compra (PMC)](../../weighted-average-cost.md).

El PMC responde: _"¿Cuál es mi coste medio combinado para esta posición?"_ El análisis de lotes FIFO responde a una pregunta distinta: _"¿Cómo se comporta cada lote de compra individual a lo largo del tiempo?"_

En lugar de fusionar todas las adquisiciones en un único conjunto, LibreFolio rastrea cada lote a través de su propio ciclo de vida —**abierto**, **parcialmente cerrado**, **totalmente cerrado**— y empareja las ventas en orden **FIFO** (primero en entrar, primero en salir) o en orden **LIFO** (último en entrar, primero en salir): el panel de lotes calcula ambos métodos y permite alternar entre ellos (véase [FIFO o LIFO](#fifo-or-lifo)).

!!! info "Complemento, no sustituto"

    El PMC es agregado y de nivel de posición. El análisis de lotes FIFO es granular y de nivel de lote. Ambas vistas son útiles: una para el coste base combinado, otra para la atribución económica lote a lote.

---

## 💡 ¿Qué es el análisis de lotes FIFO?

Un **lote** es una tanda de adquisición: por ejemplo, una compra de 100 acciones o una transferencia entrante que conserva el coste base histórico.

Cuando se produce una venta, los lotes aún abiertos se cierran en el orden del método: en FIFO primero los más antiguos, en LIFO primero los más recientes. Esto crea un historial lote a lote:

- cuánto de cada lote sigue abierto
- cuánto se ha vendido ya
- cuánto producto de venta ha generado ese lote
- cuántos ingresos se obtuvieron mientras se mantenía ese lote
- cuánta rentabilidad provino de la variación de precio frente a los ingresos en efectivo

Esto hace que el análisis de lotes FIFO sea especialmente útil cuando dos posiciones del mismo activo se compraron a precios o fechas muy distintos.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Línea temporal Vida y custodia del lote — cada barra es un lote, coloreada por el bróker custodio, con grosor proporcional a la cantidad mantenida">
</div>

La línea temporal **Vida y custodia del lote** de arriba hace visible el ciclo de vida: cada barra es un lote, coloreada según el bróker que lo mantiene actualmente, con un grosor proporcional a la cantidad que aún se conserva en ese segmento. Una barra que termina a mitad del gráfico es un lote totalmente cerrado; una barra que llega hasta "hoy" sigue abierta.

---

## 🔀 FIFO o LIFO { #fifo-or-lifo }

Un método de emparejamiento decide **qué lote abierto cierra una salida**: una venta, un ajuste saliente, la compra que cubre un corto, una transferencia a otro bróker. Nunca decide qué lotes existen.

| | FIFO | LIFO |
|---|---|---|
| Una salida cierra | primero el lote abierto más antiguo | primero el lote abierto más reciente |
| Orden de la cola | fecha de apertura, luego id de lote, ascendente | fecha de apertura, luego id de lote, descendente |

**Los lotes son los mismos en ambos métodos.** Un lote nace de una entrada —una compra, un ajuste entrante—, por lo que su fecha de apertura, su cantidad y su coste no dependen del método. Lo que cambia es cuánto de cada lote sigue abierto, qué realiza cada cierre y cuándo.

Una posición cerrada en su totalidad realiza el mismo total en ambos métodos; mientras está abierta, la parte realizada y el coste abierto difieren.

!!! example "Dos lotes, una venta"

    Con el ejemplo de [Fiscalidad](../../../../fundamentals/taxation.md#italy) — 10 unidades a 100, 10 a 120, 10 vendidas a 130 — FIFO realiza $10 \times (130 - 100) = 300$ y mantiene abierto el lote a 120. LIFO realiza
    $10 \times (130 - 120) = 100$ y mantiene el lote a 100.

Tres reglas se cumplen en ambos métodos:

- **La cola es por bróker.** Una venta cierra los lotes mantenidos en el bróker que vende.
- **Dentro de un mismo día, las entradas van antes que las salidas.** Las fechas de las transacciones no llevan hora: una compra y una venta del mismo día se aplican primero la compra, sea cual sea el orden en que se registraron.
- **Vender y recomprar el mismo día** en un bróker que permite ventas en corto toma, por tanto, un lote largo, abierto y cerrado ese mismo día, con el mismo resultado realizado que habría tenido un corto.
- **Un lote transferido conserva su fecha de compra** en la cola del bróker al que llega, cuando ambos brókers están en el análisis. Visto desde un solo bróker, las unidades llegan sin fecha de compra y el lote nace el día en que llegan, de modo que el panel y la página de un bróker pueden cerrar un lote distinto.

La ley italiana prescribe LIFO para el régimen autodeclarado y el precio medio de compra para el gestionado; véase [Fiscalidad](../../../../fundamentals/taxation.md#italy) para las fuentes y los límites del emparejamiento de LibreFolio.

---

## 📚 De los lotes a las métricas agregadas

Las rentabilidades a nivel de lote pueden acumularse en una serie de rentabilidad agregada, pero **los porcentajes no deben sumarse directamente**.

LibreFolio usa exactamente esta regla de agregación entre los lotes mostrados:

$$
\text{AggregatePnL}(t) = \sum_i \left(\text{PnL}_i(t) + \text{Income}_i(t)\right)
$$

$$
\text{AggregateOpeningValue}(t) = \sum_i \text{OriginalCost}_i
$$

$$
\text{AggregateReturn}(t) = \frac{\text{AggregatePnL}(t)}{\text{AggregateOpeningValue}(t)}
$$

Esta vista a nivel de lote ayuda a explicar **de dónde** vino la rentabilidad. Métricas de nivel superior como [ROI](../../portfolio-engine/roi.md) y [TWRR](../../portfolio-engine/twrr.md) responden a preguntas más amplias de la cartera:

- **ROI** se centra en la ganancia respecto al capital invertido
- **TWRR** neutraliza el momento de los flujos de efectivo externos
- el análisis de lotes FIFO explica la contribución y la trayectoria **dentro** de una posición

El motor FIFO produce lotes y cierres; cada precio con el que los valora procede del resolutor unificado ([Resolución de precios](../../portfolio-engine/price-resolution.md)), y lo mismo ocurre con el fallback de [estimación a coste](estimated-at-cost.md#estimated-at-cost).

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Tabla unificada de lotes — una fila por lote con fecha de apertura, rentabilidad total, valor actual, custodia y estado, exactamente las filas por lote sobre las que suman las fórmulas de agregación anteriores">
</div>

La **Tabla unificada de lotes** lista exactamente las filas por lote $i$ sobre las que suman las fórmulas de agregación anteriores — fecha de apertura, rentabilidad total, valor actual, custodia y estado —, todas filtrables al mismo conjunto visible de lotes que usan los gráficos.

---

## 📝 Ejemplo desarrollado

??? example "Ejemplo: dos lotes, un dividendo, un precio de mercado"

    Supongamos la misma acción, la misma moneda, `qbq = 1`.

    | Fecha | Evento | Cant. abierta lote A | Cant. abierta lote B | Notas |
    |------|-------|----------------|----------------|-------|
    | 2 ene | Compra 100 @ $10 | 100 | 0 | El lote A se abre con un coste original de $1,000 |
    | 10 feb | Compra 50 @ $14 | 100 | 50 | El lote B se abre con un coste original de $700 |
    | 15 mar | Dividendo $30 | 100 | 50 | Ambos lotes siguen abiertos |
    | 1 abr | Precio de mercado = $16 | 100 | 50 | Valorar ambos lotes |

    **Paso 1 — Asignar el dividendo de forma prorrateada**

    $$
    w_A = \frac{100}{100 + 50} = \frac{2}{3}
    \qquad
    w_B = \frac{50}{100 + 50} = \frac{1}{3}
    $$

    $$
    \text{Income}_A = 30 \times \frac{2}{3} = 20
    \qquad
    \text{Income}_B = 30 \times \frac{1}{3} = 10
    $$

    **Paso 2 — Rentabilidad abierta de cada lote**

    $$
    \text{RelativeReturn}_A = \frac{16}{10} - 1 = 60.00\%
    $$

    $$
    \text{RelativeReturn}_B = \frac{16}{14} - 1 \approx 14.29\%
    $$

    **Paso 3 — Valor de mercado y rentabilidad total**

    $$
    \text{OpenValue}_A = 100 \times 16 = 1,600
    \qquad
    \text{OpenValue}_B = 50 \times 16 = 800
    $$

    Como aún no se han vendido acciones, tanto el producto como el P&L realizado son cero.

    $$
    \text{TotalPnL}_A = (1,600 - 1,000) + 20 = 620
    $$

    $$
    \text{TotalReturn}_A = \frac{620}{1,000} = 62.00\%
    $$

    $$
    \text{TotalPnL}_B = (800 - 700) + 10 = 110
    $$

    $$
    \text{TotalReturn}_B = \frac{110}{700} \approx 15.71\%
    $$

    **Paso 4 — Rentabilidad agregada entre los lotes mostrados**

    $$
    \text{AggregateReturn} = \frac{620 + 110}{1,000 + 700} = \frac{730}{1,700} \approx 42.94\%
    $$

    Aunque ambos lotes pertenecen al mismo activo, sus rentabilidades difieren porque se abrieron a precios distintos.

---

## 🔗 Relacionado

- 🧮 **[Rendimiento por lote](lot-returns.md)** — rendimiento abierto, rendimiento total, escalado `qbq`
- 💱 **[Lotes en otra moneda](lots-in-another-currency.md)** — cada tramo a su propio tipo
- 🛟 **[Estimado a coste](estimated-at-cost.md)** — días sin ningún precio
- 💸 **[Asignación de ingresos](income-allocation.md)** — dividendos e intereses, lote a lote
- 🧾 **[Costes y métricas netas](costs.md)** — comisiones e impuestos, brutos y netos
- 📊 **[Precio Medio de Compra (PMC)](../../weighted-average-cost.md)** — vista de coste base combinado
- 🔁 **[Compra y venta](../../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — breve resumen del emparejamiento FIFO
- 💸 **[Dividendos e intereses](../../../../instruments/transaction-types/dividend-interest.md)** — origen de los eventos de ingresos vinculados a activos
- 💰 **[Fiscalidad](../../../../fundamentals/taxation.md)** — plusvalías, métodos de emparejamiento y la norma italiana (LIFO en el régimen autodeclarado)
- ⚙️ **[Lots Analysis Service](../../../../../developer/backend/transactions/lots_analysis_service/index.md)** — análisis en profundidad de la implementación para desarrolladores
