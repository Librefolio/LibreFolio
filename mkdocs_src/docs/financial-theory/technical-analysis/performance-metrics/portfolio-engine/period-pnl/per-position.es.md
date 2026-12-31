# 🎯 Contribución por posición {: #per-asset-contribution }

Cada fila de la vista de Período es una posición $(a,b)$, un activo en un bróker, con su propia parte del P&L del período. Las reglas formales están en [§7 Contribución del período](../period-contribution.md#7-period-contribution).

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="Vista de tabla del período">
</div>

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Las filas incluyen **todas las posiciones con actividad** en el período —una operación de tipo BUY, SELL, ADJUSTMENT, TRANSFER o REWARD— o con una cantidad en cualquiera de los dos límites:

$$
\mathcal{P} = \text{posiciones con actividad BUY/SELL/ADJUSTMENT/TRANSFER/REWARD o cantidad en alguno de los límites}
$$

---

## 📏 Valores de inicio y fin

Los valores de inicio y fin de una posición son la valoración que la propia cartera hace de ella al final de $t_0$ y de $t_1$, los dos estados de $\Delta\mathrm{UGL}$ ([§3](../position-state.md#3-position-state)):

- su precio de valoración ([§2](../position-state.md#2-valuation-price)): una cotización de mercado o, en su defecto, un precio de compra/venta — o, para un activo que aún no tiene nada más, el coste de una transferencia entrante como estimación —, un precio de operación que se reexpresa mediante cualquier desdoblamiento posterior;
- su coste base, para una posición cuyo activo no tiene ninguna valoración (`ESTIMATED_AT_COST`);
- convertidos al tipo de cambio del propio día límite.

Cuando se conoce cada fila, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$. Las filas, junto con los demás efectos del período — ingresos y costes no asignados, efecto del tipo de cambio sobre el efectivo, transferencias a valor de mercado, el residuo —, cierran $\mathrm{PnL}_{\text{period}}$, y Otros no contiene ninguna diferencia de valoración.

- **Polvo.** Una posición que queda con $10^{-5}$ unidades o menos no está recogida ni por una fila ni por la cartera, por lo que no cambia nada en la identidad ([§3](../position-state.md#3-position-state)). Su coste está en el [residuo](index.md#decomposition).
- **Transferencia interna.** Un valor mobiliario movido entre dos de tus brókers dentro del período divide su resultado: la fila del bróker emisor responde por las unidades hasta que llegan, y la del bróker receptor desde su llegada. El total no cambia; una transferencia que ya está en tránsito en $t_0$, o que sigue en tránsito en $t_1$, conserva los valores de límite simples ([§7](../period-contribution.md#7-period-contribution)).
- **Valores desconocidos.** Una posición mantenida en uno de los límites cuya ganancia/pérdida no realizada se desconoce en esa fecha — un tipo de cambio ausente, un coste incompleto — tiene un $\Delta\mathrm{UGL}(a,b)$ desconocido, nunca el lado conocido menos cero.

---

## 📈 Rentabilidad anualizada del período

El porcentaje del período, sus partes y la rentabilidad anualizada se apoyan en una sola base: el valor inicial de la posición,
como tamaño, más todo lo que entró en ella en el período. Una venta no resta nada. Una compra de 900 en una posición que vale 100
da una base de 1.000. Qué cuenta como entrada, y a qué valor:
[Rentabilidad anualizada neta — Vista por periodo](../net-annualized-return.md#period-view).

La rentabilidad anualizada lleva ese porcentaje a un año sobre el tiempo que la posición se mantuvo dentro del período:

- **mantenida en $t_1$**: desde la fecha más tardía entre $t_0$ y su lote abierto más antiguo, hasta $t_1$;
- **cerrada en el período**: desde la fecha más tardía entre $t_0$ y su primera apertura, hasta el día en que salieron sus últimas
  unidades; el período completo cuando algunas salieron de una forma que el resultado no cuenta y la posición
  ya se tenía en $t_0$
  ([Posiciones cerradas en el periodo](../net-annualized-return.md#closed-in-period)).
