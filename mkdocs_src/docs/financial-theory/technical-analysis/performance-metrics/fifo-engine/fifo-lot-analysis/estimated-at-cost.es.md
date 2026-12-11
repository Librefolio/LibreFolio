# 🛟 Estimado a coste {: #estimated-at-cost }

Cada día, un lote se valora a la marca del activo del [resolutor unificado](../../portfolio-engine/price-resolution.md): una cotización de mercado, o el precio medio de las operaciones de compra y venta de un día, arrastrado hacia delante. Un ajuste nunca es un precio, tenga o no coste base; el coste de una transferencia entrante lo es solo como [estimación](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), mientras el activo no tenga cotización ni otra operación ese día ni antes. Un día **sin ningún precio** — sin cotización de mercado, sin compra o venta y sin tal estimación ese día ni antes — **no** hace fallar el análisis: LibreFolio valora ese día la parte aún abierta de un lote largo a coste, la regla día a día que el panel aplica a una posición sin precio:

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
- **Un ajuste sin coste base.** Un ajuste sin coste, como una donación o un spin-off, abre un lote de coste cero, y ese lote vale 0 en los días valorados a coste hasta que llegue un precio. Cuenta como cero en esos días, mientras que el coste medio del panel trata ese coste como desconocido y deja la posición sin valorar. Tal fila es rara: un [ajuste](../../../../instruments/transaction-types/adjustment.md) positivo puede guardarse sin coste base solo mientras está vinculado a un desdoblamiento, y entonces no abre ningún lote, así que proviene de una versión antigua, o de una cuyo evento de desdoblamiento se cambió después a un ajuste de precio.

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

