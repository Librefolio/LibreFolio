# 🛟 Estimado a coste {: #estimated-at-cost }

Cada día, un lote se valora al precio de referencia del activo que proporciona el [resolvedor unificado](../../portfolio-engine/price-resolution.md): una cotización de mercado o el precio medio de las operaciones de compra y venta de un día, arrastrado.

Un ajuste nunca es un precio, tenga o no coste base. El coste de una transferencia entrante lo es solo como una [estimación](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), mientras el activo no tenga cotización ni ninguna otra operación en esa fecha o antes.

Un día **sin ningún precio en absoluto** —sin cotización de mercado, sin compras ni ventas y sin tal estimación en esa fecha o antes— **no** hace fallar el análisis. LibreFolio valora a coste ese día la parte aún abierta de un lote LONG, la regla día a día que el panel aplica a una posición sin precio:

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

donde $\text{OpeningValue}$ es el coste original del lote convertido en su fecha de apertura.

```mermaid
flowchart LR
    F["Primera transacción<br>del análisis"] --> C["Días valorados a coste:<br>MarketPnL = 0"]
    C --> P["Primer precio: cotización, compra, venta<br>o estimación de coste de transferencia"]
    P --> M["Valorado al precio,<br>arrastrado"]
```

La elección se hace día a día, sin mirar hacia delante. Un precio, una vez observado, se arrastra, de modo que todos los días a coste son anteriores al primer precio del activo.

Esos días abarcan desde la primera transacción del análisis hasta el día anterior a ese primer precio, o hasta la fecha de fin cuando el activo no tiene precio; no hay ninguno de esos días cuando el activo ya tiene un precio el día de la primera transacción.

---

## 🗂️ Los casos

- **Antes del primer precio.** Un lote abierto antes del primer precio del activo —por un ajuste, por ejemplo— se valora a coste desde su apertura hasta el día anterior a ese precio, incluso cuando el activo recibe un precio más adelante. Su línea de valor se mantiene plana a coste, sin ganancia ni pérdida de mercado, y después sigue al precio.
- **Ningún precio en absoluto.** Un activo sin cotización, sin compras ni ventas y sin estimación de coste de transferencia hasta la fecha de fin —uno mantenido solo mediante ajustes, o mediante transferencias sin coste base— se valora a coste todos los días. El resumen del lote informa de `value_source = ESTIMATED_AT_COST`.
- **Un precio en la fecha de fin o antes.** Si hay un precio en la fecha de fin o antes, el resumen valora el lote a ese precio en su lugar: `value_source = MARKET_PRICE`, la etiqueta de cualquier precio de referencia, cotización, operación o estimación de coste de transferencia.
- **Solo transferencias con coste base.** Un activo que llegó únicamente mediante esas transferencias no tiene ningún día a coste: desde su primera transferencia se valora a ese coste, convertido al tipo de cambio de cada día, y las series de precios tienen un punto para él, marcado como estimado.
- **Un precio sin tipo de cambio.** Un día cuyo precio de referencia no tiene tipo de cambio a la moneda objetivo no se valora a coste: un lote aún abierto no tiene valor ese día y, en la fecha de fin, el resumen del lote no tiene valor ni `value_source`.
- **Un ajuste sin coste base.** Un ajuste sin coste, como una donación o un spin-off, abre un lote de coste cero, con valor 0 en los días valorados a coste hasta que llegue un precio. En cambio, el coste medio del panel trata ese coste como desconocido y deja la posición sin valorar.

??? info "De dónde viene un lote de coste cero"

    Un [ajuste](../../../../instruments/transaction-types/adjustment.md) positivo puede guardarse sin coste base solo mientras está vinculado a un desdoblamiento, y en ese caso no abre ningún lote. Por tanto, un lote de coste cero procede de una fila guardada por una versión anterior, o de una cuyo evento de desdoblamiento se cambió después a un ajuste de precio.

---

## 👁️ Qué muestra el lote en esos días

- el lote sigue mostrando valor residual
- los ingresos ya realizados siguen siendo visibles
- los dividendos o intereses asignados siguen siendo visibles
- **la volatilidad no realizada queda temporalmente subestimada**
- `market_pnl = 0`, y sin Rendimiento abierto: no hay ningún precio de mercado que comparar con la referencia
- sin ROI ni TWRR en el historial de rendimiento de los lotes, que solo tiene en cuenta los días con precio

!!! info "Interpretación"

    «Estimado a coste» es un fallback operativo y conservador. Significa: _"Sabemos cuánto pagaste, pero actualmente no sabemos cuánto pagaría el mercado."_

La advertencia de calidad de datos `CURRENT_PRICE_ASSUMED_AT_COST` — *"No hay precio de mercado disponible entre {date_from} y {date_to} — valor abierto estimado a coste, P&L de mercado excluido"* — identifica exactamente esos días. Se emite siempre que existan tales días y se solicite el resumen del lote o el historial de valor, retorno, precio o rendimiento.
