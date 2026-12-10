# 🔬 Análisis de lotes FIFO

El análisis de lotes FIFO es el complemento **por lote** del [Precio Medio de Compra (PMC)](../weighted-average-cost.md).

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

**Los lotes son los mismos en ambos métodos.** Un lote nace de una entrada —una compra, un ajuste entrante—, por lo que su fecha de apertura, su cantidad y su coste no dependen del método. Lo que cambia es cuánto de cada lote sigue abierto, qué realiza cada cierre y cuándo. Una posición cerrada en su totalidad realiza el mismo total en ambos métodos; mientras está abierta, la parte realizada y el coste abierto difieren. Con el ejemplo de [Fiscalidad](../../../fundamentals/taxation.md#italy) — 10 unidades a 100, 10 a 120, 10 vendidas a 130 — FIFO realiza $10 \times (130 - 100) = 300$ y mantiene abierto el lote a 120; LIFO realiza $10 \times (130 - 120) = 100$ y mantiene el lote a 100.

Tres reglas se cumplen en ambos métodos:

- **La cola es por bróker.** Una venta cierra los lotes mantenidos en el bróker que vende.
- **Dentro de un mismo día, las entradas van antes que las salidas.** Las fechas de las transacciones no llevan hora: una compra y una venta del mismo día se aplican primero la compra, sea cual sea el orden en que se registraron. Por tanto, vender y recomprar el mismo día en un bróker que permite ventas en corto toma un lote largo, abierto y cerrado ese mismo día, con el mismo resultado realizado que habría tenido un corto.
- **Un lote transferido conserva su fecha de compra** en la cola del bróker al que llega, cuando ambos brókers están en el análisis. Visto desde un solo bróker, las unidades llegan sin fecha de compra y el lote nace el día en que llegan, de modo que el panel y la página de un bróker pueden cerrar un lote distinto.

La ley italiana prescribe LIFO para el régimen autodeclarado y el precio medio de compra para el gestionado; véase [Fiscalidad](../../../fundamentals/taxation.md#italy) para las fuentes y los límites del emparejamiento de LibreFolio.

---

## 🧮 Rentabilidad abierta por lote

La **rentabilidad abierta** aísla el movimiento **solo de precio** de un lote respecto a su precio de referencia de apertura.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ es la marca del activo según el [resolutor unificado](../portfolio-engine/price-resolution.md): en la fecha final para el resumen del lote, y en cada día para el historial de rentabilidad. La referencia depende de qué abrió el lote:

- **Una operación** — una compra, o una venta que abre un lote corto: el propio precio unitario del lote, incluso cuando el activo tiene una cotización de mercado ese día. Una operación es un precio.
- **Un ajuste** — una posición de apertura, una sucesión, una transferencia desde un bróker no seguido: su coste base es un coste, no un precio, así que la referencia es la marca del activo en el día de apertura. Es decir, el precio del último día, igual o anterior a este, del que se disponga —su cotización de mercado o, si no hay cotización, el precio medio de sus operaciones de compra y venta, nunca un ajuste—, arrastrado hacia delante. Para un activo que aún no tiene nada más, el coste de una transferencia entrante también es un precio de ese tipo, como [estimación](../portfolio-engine/price-resolution.md#transfer-cost-estimate): una transferencia desde un bróker fuera del alcance, sobre un activo sin cotización y sin ninguna otra operación ese día ni antes, recibe su propio coste como referencia, marcado como fallback (`REFERENCE_PRICE_FALLBACK`).
- **Un ajuste anterior a cualquier precio** — sin cotización, compra, venta ni estimación de coste de transferencia en su día de apertura o antes: el propio precio unitario del lote, su coste base por unidad. Sin coste base, ese precio es cero y el lote no tiene rentabilidad abierta.

`reference_price_source` es `exact` para una cotización de mercado del propio día de apertura y para el precio propio del lote, y `fallback` para una cotización arrastrada desde un día anterior o un precio derivado de operaciones. El banner de calidad de datos informa de ese fallback (`REFERENCE_PRICE_FALLBACK`) y de un ajuste sin precio en su día de apertura o antes (`REFERENCE_PRICE_UNAVAILABLE`).

Cada precio se convierte a la moneda objetivo al tipo de cambio de su propio día: $\text{MarketPrice}$ al tipo del día que valora, la referencia al tipo de la fecha de apertura, incluso cuando se arrastró desde una cotización u operación anterior. Por tanto, para un precio en una moneda distinta de la objetivo, la rentabilidad abierta incluye la variación del tipo de cambio desde la apertura.

Esta métrica excluye dividendos, intereses y el producto de ventas realizadas. Responde a: _"¿Cuánto se ha movido el precio de mercado desde que se abrió este lote?"_

!!! example "Un lote recibido por sucesión"

    Un activo cotiza a 50 el 7 de marzo y se compra a 52 el 9 de marzo, sin cotización desde entonces. Un lote recibido por sucesión el 10 de marzo tiene una referencia de **52**: la compra es el precio más reciente del activo en ese día o antes, arrastrado hacia delante. Su `reference_price_source` es `fallback`, ya que 52 no es una cotización del 10 de marzo; una cotización del propio 10 de marzo sería la referencia, con `exact`.

!!! tip "El precio propio del lote, en el eje de cotización"

    Cuando la referencia es el precio propio del lote, LibreFolio lo escala a la convención de cotización del activo. Así se evitan rentabilidades porcentuales engañosas en instrumentos cotizados por 100 unidades nominales. Una marca del resolutor ya está en ese eje.

    La referencia es entonces $\text{OpeningUnitPrice}\times qbq$. Con `qbq = 100`, un bono comprado a `0,992` se compara con el eje de cotización de mercado como `99,20`, no como `0,992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Gráfico PMC / Precio de mercado — una burbuja por lote, coloreada según el bróker de apertura, dimensionada por el valor de apertura y representada frente a la línea de precio de mercado">
</div>

El gráfico **PMC / Precio de mercado** representa cada lote como una burbuja frente a la línea de precio de mercado: el color de la burbuja indica el bróker donde se abrió el lote y el tamaño de la burbuja escala con el valor de apertura del lote. Un lote cuyo valor actual se estima a coste — su activo no tiene ningún precio en la fecha final, véase [Estimado a coste](#estimated-at-cost) — se dibuja con un contorno discontinuo.

---

## 💰 Rentabilidad total por lote

La **rentabilidad total** es más amplia que la rentabilidad abierta. Incluye el valor de mercado restante del lote, cualquier producto de venta ya realizado de ese lote — un ajuste saliente no añade ninguno, al no tener valor — y cualquier ingreso asignado recibido mientras se mantuvo el lote.

El cálculo de lotes de LibreFolio usa exactamente estos componentes:

$$
\text{OpeningValue} = \text{OriginalCost}
$$

$$
\text{Proceeds}(t) = \sum \text{Closure Proceeds} \text{ up to } t
$$

$$
\text{TotalValue}(t) = \text{OpenValue}(t) + \text{Proceeds}(t)
$$

$$
\text{PnL}(t) = \text{TotalValue}(t) - \text{OriginalCost}
$$

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL}
$$

$$
\text{RealizedPnL} = \sum \text{Closure Realized PnL}
$$

$$
\text{AssetIncome} = \sum_t \text{Income}_i(t)
$$

$$
\text{TotalPnL} = \text{MarketPnL} + \text{RealizedPnL} + \text{AssetIncome}
$$

Cada importe está en la moneda objetivo del análisis. Para un lote comprado o vendido en otra moneda, cada cierre convierte sus dos componentes en sus propias fechas — véase [Lotes en otra moneda](#lots-in-another-currency).

Para el resumen escalar del lote, el porcentaje de rentabilidad es:

$$
\text{TotalReturn} = \frac{\text{TotalPnL}}{\text{OpeningValue}}
$$

Para el historial de rentabilidad a lo largo del tiempo, LibreFolio usa:

$$
\text{TotalReturn}(t) = \frac{\text{TotalValue}(t) + \text{Income}(t)}{\text{OriginalCost}} - 1
$$

Esto responde a: _"¿Cuál es la rentabilidad económica completa de este lote, incluyendo tanto el movimiento del precio como el rendimiento en efectivo?"_

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" alt="Gráfico de comparación Valor / Rentabilidad en modo Rentabilidad — porcentaje de rentabilidad por lote desde la propia fecha de apertura de cada lote">
</div>

El gráfico de comparación **Valor / Rentabilidad**, en modo **Rentabilidad**, representa exactamente este porcentaje — una línea por lote, cada una medida desde su propia fecha de apertura, sobre el conjunto de lotes seleccionado actualmente.

### 💱 Lotes en otra moneda {: #lots-in-another-currency }

Los dos componentes de un cierre se convierten a la moneda objetivo **cada uno en su propia moneda, en su propia fecha**: el coste de las unidades en la moneda del lote en la fecha de apertura del lote — el tipo de cambio de compra — y el precio de cierre en la moneda de la transacción de cierre en la fecha de cierre — el tipo de cambio de venta. Siendo $\text{Convert}(x, ccy, D)$ el importe $x$ en la moneda $ccy$ convertido a la moneda objetivo al tipo de la fecha $D$, un cierre de $q$ unidades de un lote largo abierto en $D_{\text{open}}$ a $\text{LotUnitCost}$ en $ccy_{\text{lot}}$, y cerrado en $D_{\text{close}}$ a $\text{ClosePrice}$ en $ccy_{\text{close}}$, da:

$$
\text{Closure Proceeds} = \text{Convert}\left(q \cdot \text{ClosePrice},\ ccy_{\text{close}},\ D_{\text{close}}\right)
$$

$$
\text{Closure Cost} = \text{Convert}\left(q \cdot \text{LotUnitCost},\ ccy_{\text{lot}},\ D_{\text{open}}\right)
$$

$$
\text{Closure Realized PnL} = \text{Closure Proceeds} - \text{Closure Cost}
$$

$\text{ClosePrice}$ es el precio unitario de una venta, en la moneda de la venta, o cero, en la moneda del lote, para un ajuste saliente, que no tiene valor (véase [Ajustes salientes](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)). $ccy_{\text{close}}$ no tiene por qué ser $ccy_{\text{lot}}$: un lote trasladado a un bróker de otra moneda y vendido allí convierte la venta desde esa moneda. Un lote corto refleja la regla: realiza el producto de su venta de apertura, $\text{Convert}(q \cdot \text{LotUnitCost}, ccy_{\text{lot}}, D_{\text{open}})$, menos el coste de la compra que lo cierra, $\text{Convert}(q \cdot \text{ClosePrice}, ccy_{\text{close}}, D_{\text{close}})$.

Cuando un lote se compra y se vende en una sola moneda, con tipos de cambio $r_{\text{open}}$ y $r_{\text{close}}$ en las dos fechas, su resultado realizado se descompone en la ganancia de precio al tipo de cambio de venta y la variación del tipo de cambio sobre el coste de las unidades vendidas:

$$
\text{Closure Realized PnL} = q\,(\text{ClosePrice} - \text{LotUnitCost})\,r_{\text{close}} + q\,\text{LotUnitCost}\,(r_{\text{close}} - r_{\text{open}})
$$

La variación del tipo de cambio entre la compra y la venta se realiza, por tanto, con las unidades, como en el panel, donde el producto de una venta se convierte en su fecha y las unidades salen a su coste histórico (véase [PMC](../weighted-average-cost.md)). Un tipo de cambio ausente deja el P&L realizado del cierre como desconocido, y con él el $\text{RealizedPnL}$ del lote: nunca se calcula a partir de los importes nativos.

El coste de cada cierre se convierte en la fecha de apertura, como $\text{OriginalCost}$, por lo que el P&L de mercado de un lote largo es el valor de sus unidades abiertas menos su coste al tipo de cambio de compra:

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = \text{OpenValue} - \left(\text{OriginalCost} - \sum \text{Closure Cost}\right)
$$

Un lote largo totalmente cerrado no tiene P&L de mercado: los costes de sus cierres suman su $\text{OriginalCost}$, y todo su P&L está realizado.

!!! example "Un lote en dólares, moneda objetivo EUR"

    Compra 1 unidad a 100 USD cuando 1 USD = 1.00 EUR; véndela a 110 USD cuando 1 USD = 0.90 EUR.

    $$
    \text{Closure Proceeds} = 110 \times 0.90 = 99 \text{ EUR}
    \qquad
    \text{Closure Cost} = 100 \times 1.00 = 100 \text{ EUR}
    $$

    $$
    \text{RealizedPnL} = 99 - 100 = -1 \text{ EUR}
    \qquad
    \text{MarketPnL} = \text{PnL} - \text{RealizedPnL} = (99 - 100) - (-1) = 0
    $$

    La ganancia de precio, $10 \times 0.90 = +9$ EUR, se ve superada por la caída del dólar sobre el coste, $100 \times (0.90 - 1.00) = -10$ EUR. Convertir el P&L realizado nativo, 10 USD, al tipo de cambio de venta informaría en cambio de $+9$ EUR realizados y $-10$ EUR de P&L de mercado sobre un lote que ya no se mantiene; el total, $-1$ EUR, es el mismo en ambos casos.

---

## ⚙️ Escalado de qbq

Algunos instrumentos se cotizan **por cantidad base**, no por unidad simple. LibreFolio llama a esta cantidad base `qbq` (`quote_base_quantity`).

- Para la mayoría de acciones, `qbq = 1`
- Para muchos bonos, `qbq = 100`

La regla exacta de valoración es:

$$
\text{HoldingValue}(qty, price, qbq) = \left(\frac{qty}{qbq}\right)\cdot price
$$

$$
\text{OpenValue}(t) = \left(\frac{\text{OpenQuantity}(t)}{qbq}\right)\cdot \text{MarketPrice}(t)
$$

!!! warning "El escalado de qbq importa"

    Supongamos un bono con cantidad nominal de 1.000 y cotizado a **101,50 por 100 nominales**.

    - `qbq = 100`
    - cantidad del lote = `1.000`
    - valor de mercado = `(1.000 / 100) × 101,50 = 1.015,00`

    Si comparas `101,50` directamente con un coste base por unidad simple como `0,992`, obtienes un absurdo, porque los dos números viven en escalas diferentes.

    La comparación correcta reescala el coste del lote al eje de cotización de mercado:

    $$
    0,992 \times 100 = 99,20
    $$

    Así, la comparación de precios significativa es **101,50 frente a 99,20**, no **101,50 frente a 0,992**.

Sin este escalado, las rentabilidades y valoraciones de los bonos pueden desviarse en órdenes de magnitud.

---

## 🛟 Estimado a coste {: #estimated-at-cost }

Cada día, un lote se valora a la marca del activo del [resolutor unificado](../portfolio-engine/price-resolution.md): una cotización de mercado, o el precio medio de las operaciones de compra y venta de un día, arrastrado hacia delante. Un ajuste nunca es un precio, tenga o no coste base; el coste de una transferencia entrante lo es solo como [estimación](../portfolio-engine/price-resolution.md#transfer-cost-estimate), mientras el activo no tenga cotización ni otra operación ese día ni antes. Un día **sin ningún precio** — sin cotización de mercado, sin compra o venta y sin tal estimación ese día ni antes — **no** hace fallar el análisis: LibreFolio valora ese día la parte aún abierta de un lote largo a coste, la regla día a día que el panel aplica a una posición sin precio:

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

siendo $\text{OpeningValue}$ el coste original del lote convertido en su fecha de apertura. La elección se hace día a día, sin mirar hacia delante. Un precio, una vez observado, se arrastra hacia delante, por lo que estos días son todos anteriores a la primera cotización, compra, venta o estimación de coste de transferencia del activo: van desde la primera transacción del análisis hasta el día anterior a ese primer precio, o hasta la fecha final cuando el activo no tiene ninguno — y no hay ninguno cuando el activo ya tiene un precio el día de la primera transacción.

- **Antes del primer precio.** Un lote abierto antes del primer precio del activo — por un ajuste, por ejemplo — se valora a coste desde su apertura hasta el día anterior a ese precio, incluso cuando el activo recibe precio más tarde: su línea de valor se mantiene plana a coste, sin ganancia ni pérdida de mercado, y luego sigue el precio.
- **Ningún precio en absoluto.** Un activo sin cotización, compra, venta ni estimación de coste de transferencia hasta la fecha final — uno mantenido solo mediante ajustes, o mediante transferencias sin coste base — se valora a coste todos los días, y el resumen del lote informa `value_source = ESTIMATED_AT_COST`. Con un precio en la fecha final o antes, el resumen valora el lote a ese precio en su lugar: `value_source = MARKET_PRICE`, la etiqueta de cualquier marca, cotización, operación o estimación de coste de transferencia. Un activo que llegó solo mediante transferencias con coste base no tiene, por tanto, ningún día a coste: desde su primera transferencia se valora a ese coste, convertido al tipo de cambio de cada día, y las series de precios tienen un punto para él, marcado como estimado.
- **Un precio sin tipo de cambio.** Un día cuya marca no tiene tipo de cambio a la moneda objetivo no se valora a coste: un lote aún abierto no tiene valor ese día, y en la fecha final el resumen del lote no tiene valor ni `value_source`.
- **Un ajuste sin coste base.** Un ajuste sin coste, como una donación o un spin-off, abre un lote de coste cero, y ese lote vale 0 en los días valorados a coste hasta que llegue un precio. Cuenta como cero en esos días, mientras que el coste medio del panel trata ese coste como desconocido y deja la posición sin valorar. Tal fila es rara: un [ajuste](../../../instruments/transaction-types/adjustment.md) positivo puede guardarse sin coste base solo mientras está vinculado a un desdoblamiento, y entonces no abre ningún lote, así que proviene de una versión antigua, o de una cuyo evento de desdoblamiento se cambió después a un ajuste de precio.

Implicación práctica, en los días valorados a coste:

- el lote sigue mostrando valor residual
- el producto ya realizado sigue siendo visible
- los dividendos o intereses asignados siguen siendo visibles
- **la volatilidad no realizada queda temporalmente subestimada**
- `market_pnl = 0`, y ninguna rentabilidad abierta: no hay precio de mercado con el que comparar la referencia
- ninguna ROI ni TWRR en el historial de rendimiento de lotes, que solo lee días con precio

!!! info "Interpretación"

    El estimado a coste es un fallback operativo conservador. Significa: _"Sabemos lo que pagaste, pero actualmente no sabemos lo que pagaría el mercado."_

El aviso de calidad de datos `CURRENT_PRICE_ASSUMED_AT_COST` — *"No hay precio de mercado disponible entre {date_from} y {date_to} — valor abierto estimado a coste, P&L de mercado excluido"* — nombra exactamente esos días: desde la primera transacción hasta el día anterior al primer precio del activo, o hasta la fecha final cuando el activo no tiene ninguno. Se emite siempre que existan tales días y se solicite el resumen del lote o el historial de valor, rentabilidad, precio o rendimiento.

---

## 💸 Asignación de ingresos entre lotes {: #income-allocation-across-lots }

Los dividendos e intereses vinculados a un activo (y el valor de un REWARD, ingreso en especie, asignado como un dividendo) se asignan **de forma prorrateada entre los lotes largos elegibles el día anterior a la fecha del ingreso (D-1)**, y solo entre lotes mantenidos **en el bróker pagador**.

Regla exacta de asignación:

$$
w_i(D) = \frac{\text{EligibleQty}_i(D)}{\sum_j \text{EligibleQty}_j(D)}, \qquad
\text{EligibleQty}_i(D) = \text{OpenQty}_i(D-1)
$$

$$
\text{Income}_i = \text{Convert}(I, ccy, D)\cdot w_i(D)
$$

Donde:

- $I$ = importe del ingreso recibido en la fecha $D$
- $\text{Convert}(I, ccy, D)$ = ingreso convertido a la moneda objetivo en la fecha $D$
- $\text{EligibleQty}_i(D)$ = cantidad del lote $i$ abierta en el **bróker pagador** en $D-1$ (la cantidad que salió de
  ese bróker en tránsito sigue contando como originada allí)
- solo los lotes largos participan en el denominador

La regla de **D-1** mantiene limpio el día de registro: una compra realizada *el mismo* día del ingreso no devenga esa distribución, y un lote vendido el día anterior tampoco. Los lotes elegibles más grandes reciben una parte mayor; los lotes mantenidos en otros brókers, o que aún no son (o ya no son) elegibles, no reciben nada.

El ingreso conserva su signo: una corrección negativa de un dividendo o de un pago de intereses reduce el ingreso del lote, al igual que en el panel.

!!! warning "Cambiado en FIFO v5"

    Las versiones anteriores usaban la propia fecha del ingreso con **todos** los brókers ($\text{OpenQty}_i(t)$ sobre cada lote).
    El motor actual usa la elegibilidad en D-1 limitada al bróker pagador. Si ningún lote es elegible, el ingreso se
    conserva como **ingreso huérfano a nivel de activo** (nunca se descarta, nunca se asigna al lote equivocado).

!!! tip "Regla de conservación"

    Los importes asignados a los lotes suman exactamente el total del evento de ingreso convertido. El ingreso se distribuye, no se crea.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-custody-modal" alt="Modal de detalle del lote — la fila Ingreso del activo muestra el dividendo/interés prorrateado asignado a este lote concreto, junto con la insignia Estimado a coste cuando el valor actual del lote se estima a coste">
</div>

La fila **Ingreso del activo** del modal de detalle del lote es exactamente $\text{Income}_i$ de la fórmula anterior — la porción prorrateada que recibió este lote concreto. Cuando el valor actual del lote se estima a coste — su activo no tiene ningún precio en la fecha final —, el mismo modal muestra también la insignia **Estimado a coste** de la sección anterior.

---

## 💸 Costes y métricas netas {: #costs-and-net-metrics }

Las comisiones y los impuestos (`FEE`, `TAX`) vinculados a un activo se asignan a los lotes mediante una **escalera determinista de emparejamiento de operaciones**, y luego se restan para producir cifras **netas** junto a las brutas.

### 🧭 Asignación determinista de costes

Un **cargo vinculado** — una comisión o un impuesto que vinculaste a la compra o a la venta por la que se pagó — va directamente a los lotes que abrió o cerró esa operación, sea cual sea su fecha: una comisión sobre la compra de la mañana permanece en el lote de la mañana; un impuesto sobre plusvalías registrado tres días después de una venta recae sobre los lotes que cerró esa venta. El vínculo hace que el destino sea seguro: el cargo nunca se comparte con las demás operaciones de su día. Un cargo vinculado cuya operación queda fuera del análisis (después de su fecha final) permanece sin asignar, como coste huérfano con su propio aviso, hasta que la operación entre en el análisis.

Una comisión o un impuesto vinculado a un **dividendo o a un interés** — una comisión de cobro, una retención — sigue a ese ingreso: se reparte entre los lotes que lo devengaron, los lotes abiertos el día anterior al ingreso, en proporción a sus cantidades, exactamente igual que el propio ingreso. Un dividendo de 50 € con el lote A manteniendo 10 unidades y el lote B 30 el día anterior da a A 12,50 € y a B 37,50 €; una comisión de cobro de 1 € vinculada a él da a A 0,25 € y a B 0,75 €, incluso cuando una compra del mismo día abrió un tercer lote. Cuando ningún lote devengó el ingreso, el cargo vinculado permanece como coste huérfano junto a dicho ingreso, con su propio aviso; cuando el ingreso es posterior al final del análisis, el cargo espera, como sucede con una operación.

Un cargo vinculado nunca entra en el coste base de la compra por la que se pagó. El coste del lote, el precio medio y el P&L bruto siguen siendo lo que se compró; el cargo se lista entre las comisiones o impuestos del lote ($\text{Fees}_i$, $\text{Taxes}_i$ en *Bruto frente a neto* más abajo), de modo que solo cambian las cifras netas. Una comisión de 9 € sobre una compra de 10 unidades por 500 € da un lote que costó 500 € (50 € por unidad) y soporta 9 € de comisiones.

Los demás cargos forman un grupo de costes (mismo bróker, mismo día, mismo tipo, misma moneda), que se empareja con el primer destino no vacío en este orden:

| Coste | Orden de emparejamiento |
|------|----------------|
| `FEE` | operaciones del mismo día → operaciones del día anterior → posiciones abiertas → huérfano de activo |
| `TAX` | ingresos del mismo día → operaciones del mismo día → ingresos del día anterior → operaciones del día anterior → posiciones abiertas → huérfano de activo |

Dentro de una operación emparejada, el coste **pasa exactamente a los lotes que tocó esa operación** — el coste de una compra recae sobre el lote que abrió, el de una venta sobre los lotes que consumió según el método en pantalla —, de modo que la atribución de costes nunca contradice el propio emparejamiento. Los importes se convierten a la moneda objetivo y se almacenan como magnitudes positivas.

!!! tip "Conservación"

    Por grupo, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. Un coste que no encuentra
    ningún lote elegible (p. ej., una comisión registrada después de que la posición se cerrara por completo) se convierte en **coste huérfano
    a nivel de activo** en lugar de descartarse o forzarse sobre un lote no relacionado.

### ⚖️ Bruto frente a neto

Con los costes atribuidos por lote, LibreFolio informa tanto del rendimiento bruto como del neto:

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

donde $\text{TotalPnL}_i$ ya **incluye** los ingresos (P&L de mercado + P&L realizado + ingresos del activo). La serie de historial de valor por lote informa en cambio un P&L neto *solo de capital*, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$, que **excluye** los ingresos — cada línea neta refleja su propia contraparte bruta menos los costes.

La rentabilidad anualizada del lote usa la rentabilidad **neta**, no la bruta:

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

con $d_i$ desde la fecha de apertura hasta la fecha de cierre para los lotes cerrados, o hasta la fecha final del análisis para los lotes abiertos. Las ventanas inferiores a 30 días no devuelven ningún valor anualizado; véase [Rentabilidad anualizada neta](../portfolio-engine/net-annualized-return.md).

!!! example "Números canónicos"

    Compra 10×100, venta 4×120, precio actual 110, dividendo 50, comisiones 8, impuestos 5:
    P&L total bruto $= 60 + 80 + 50 = 190$; P&L total neto $= 190 - 13 = 177$; sobre un valor de apertura de 1.000, eso es una
    rentabilidad total bruta del **19%** frente a una neta del **17,7 %**.

Los costes con `asset_id = null` **no** forman parte de esta vista a nivel de lote — son de nivel de cartera y los gestiona
el [Portfolio Engine](../portfolio-engine/roi.md). Véase
[Comisiones e impuestos](../../../instruments/transaction-types/fee.md) para la teoría a nivel de instrumento.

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

Esta vista a nivel de lote ayuda a explicar **de dónde** vino la rentabilidad. Métricas de nivel superior como [ROI](../portfolio-engine/roi.md) y [TWRR](../portfolio-engine/twrr.md) responden a preguntas más amplias de la cartera:

- **ROI** se centra en la ganancia respecto al capital invertido
- **TWRR** neutraliza el momento de los flujos de efectivo externos
- el análisis de lotes FIFO explica la contribución y la trayectoria **dentro** de una posición

La búsqueda de precios queda deliberadamente fuera del propio motor FIFO. El motor produce lotes y cierres, y solo pide un precio para dar su referencia a un lote abierto por un ajuste; `LotsAnalysisService` responde a partir del resolutor unificado ([Resolución de precios](../portfolio-engine/price-resolution.md)), y luego aplica el mismo resolutor y el fallback de estimación a coste al derivar las métricas de valoración.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Tabla unificada de lotes — una fila por lote con fecha de apertura, rentabilidad total, valor actual, custodia y estado, exactamente las filas por lote sobre las que suman las fórmulas de agregación anteriores">
</div>

La **Tabla unificada de lotes** lista exactamente las filas por lote $i$ sobre las que suman las fórmulas de agregación anteriores — fecha de apertura, rentabilidad total, valor actual, custodia y estado —, todas filtrables al mismo conjunto visible de lotes que usan los gráficos.

---

## 🔗 Relacionado

- 📊 **[Precio Medio de Compra (PMC)](../weighted-average-cost.md)** — vista de coste base combinado
- 🔁 **[Compra y venta](../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — breve resumen del emparejamiento FIFO
- 💸 **[Dividendos e intereses](../../../instruments/transaction-types/dividend-interest.md)** — origen de los eventos de ingresos vinculados a activos
- 💰 **[Fiscalidad](../../../fundamentals/taxation.md)** — plusvalías, métodos de emparejamiento y la norma italiana (LIFO en el régimen autodeclarado)
- ⚙️ **[Lots Analysis Service](../../../../developer/backend/transactions/lots_analysis_service/index.md)** — análisis en profundidad de la implementación para desarrolladores
