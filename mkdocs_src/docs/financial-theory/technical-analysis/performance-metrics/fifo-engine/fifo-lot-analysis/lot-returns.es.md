# 🧮 Rendimiento por lote

Dos rentabilidades por lote: la **rentabilidad abierta**, solo el movimiento del precio, y la **rentabilidad total**, todo lo que el lote ha generado. Ambas leen el precio en el eje de cotización del activo, que fija el escalado `qbq`.

## 🧮 Rentabilidad abierta por lote

La **rentabilidad abierta** aísla el movimiento **solo de precio** de un lote respecto a su precio de referencia de apertura.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ es la marca del activo según el [resolutor unificado](../../portfolio-engine/price-resolution.md): en la fecha final para el resumen del lote, y en cada día para el historial de rentabilidad. La referencia depende de qué abrió el lote:

- **Una operación** — una compra, o una venta que abre un lote corto: el propio precio unitario del lote, incluso cuando el activo tiene una cotización de mercado ese día. Una operación es un precio.
- **Un ajuste** — una posición de apertura, una sucesión, una transferencia desde un bróker no seguido: su coste base es un coste, no un precio, así que la referencia es la marca del activo en el día de apertura. Es decir, el precio del último día, igual o anterior a este, del que se disponga —su cotización de mercado o, si no hay cotización, el precio medio de sus operaciones de compra y venta, nunca un ajuste—, arrastrado hacia delante.
- **Una transferencia como primer precio** — para un activo que aún no tiene nada más, el coste de una transferencia entrante también es un precio de ese tipo, como [estimación](../../portfolio-engine/price-resolution.md#transfer-cost-estimate). Una transferencia desde un bróker fuera del alcance, sobre un activo sin cotización y sin ninguna otra operación ese día ni antes, recibe su propio coste como referencia, marcado como fallback (`REFERENCE_PRICE_FALLBACK`).
- **Un ajuste anterior a cualquier precio** — sin cotización, compra, venta ni estimación de coste de transferencia en su día de apertura o antes: el propio precio unitario del lote, su coste base por unidad. Sin coste base, ese precio es cero y el lote no tiene rentabilidad abierta.

`reference_price_source` es `exact` para una cotización de mercado del propio día de apertura y para el precio propio del lote, y `fallback` para una cotización arrastrada desde un día anterior o un precio derivado de operaciones. El banner de calidad de datos informa de ese fallback (`REFERENCE_PRICE_FALLBACK`) y de un ajuste sin precio en su día de apertura o antes (`REFERENCE_PRICE_UNAVAILABLE`).

Cada precio se convierte a la moneda objetivo al tipo de cambio de su propio día: $\text{MarketPrice}$ al tipo del día que valora, la referencia al tipo de la fecha de apertura, incluso cuando se arrastró desde una cotización u operación anterior.

Por tanto, para un precio en una moneda distinta de la objetivo, la rentabilidad abierta incluye la variación del tipo de cambio desde la apertura.

Esta métrica excluye dividendos, intereses y el producto de ventas realizadas. Responde a: _"¿Cuánto se ha movido el precio de mercado desde que se abrió este lote?"_

!!! example "Un lote recibido por sucesión"

    Un activo cotiza a 50 el 7 de marzo y se compra a 52 el 9 de marzo, sin cotización desde entonces. Un lote recibido por sucesión el 10 de marzo tiene una referencia de **52**: la compra es el precio más reciente del activo en ese día o antes, arrastrado hacia delante.

    Su `reference_price_source` es `fallback`, ya que 52 no es una cotización del 10 de marzo; una cotización del propio 10 de marzo sería la referencia, con `exact`.

!!! tip "El precio propio del lote, en el eje de cotización"

    Cuando la referencia es el precio propio del lote, LibreFolio lo escala a la convención de cotización del activo. Así se evitan rentabilidades porcentuales engañosas en instrumentos cotizados por 100 unidades nominales. Una marca del resolutor ya está en ese eje.

    La referencia es entonces $\text{OpeningUnitPrice}\times qbq$. Con `qbq = 100`, un bono comprado a `0,992` se compara con el eje de cotización de mercado como `99,20`, no como `0,992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="Gráfico PMC / Precio de mercado — una burbuja por lote, coloreada según el bróker de apertura, dimensionada por el valor de apertura y representada frente a la línea de precio de mercado">
</div>

Cada burbuja es un lote, representado frente a la línea de precio de mercado: su color indica el bróker donde se abrió el lote, su tamaño el valor de apertura del lote. Un lote cuyo valor actual está [estimado a coste](estimated-at-cost.md#estimated-at-cost) tiene un contorno discontinuo.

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

Cada importe está en la moneda objetivo del análisis. Para un lote comprado o vendido en otra moneda, cada cierre convierte sus dos componentes en sus propias fechas — véase [Lotes en otra moneda](lots-in-another-currency.md#lots-in-another-currency).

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

