# 🎯 Contribución por activo {: #per-asset-contribution }

<span id="contribucion-por-activo"></span>

Para cada posición $(a,b)$:

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

El conjunto de posiciones incluye **toda la actividad** del período:

$$
\mathcal{P} = \text{posiciones con actividad BUY/SELL/ADJUSTMENT/TRANSFER/REWARD o cantidad en el límite}
$$

Los valores inicial y final de una posición son la valoración propia de la cartera al final de $t_0$ y de $t_1$, los dos estados de $\Delta\mathrm{UGL}$ ([Motor de cartera — §3](../position-state.md#3-position-state)):

- su cotización ([§2](../position-state.md#2-valuation-price)): una cotización de mercado o, si no, un precio de compra/venta —o, para un activo sin nada más todavía, el coste de una transferencia entrante como estimación—, con un precio de operación que se reexpresa a través de cualquier desdoblamiento posterior;
- su coste base, para una posición cuyo activo no tiene ninguna cotización (`ESTIMATED_AT_COST`);
- convertidos al tipo de cambio del propio día límite.

Las filas, por tanto, cuadran con la cartera: cuando se conoce cada fila, $\sum_{(a,b)} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL}$, y las filas más los otros efectos del período —ingresos y costes no asignados, efecto del tipo de cambio sobre el efectivo, transferencias a valor de mercado, el residual— cierran $\mathrm{PnL}_{\text{period}}$. Otros no contiene ninguna diferencia de valoración. Una posición que queda con $10^{-5}$ unidades o menos —polvo— no la mantiene ni una fila ni la cartera, así que no cambia nada en la identidad ([§3](../position-state.md#3-position-state)); su coste está en el residual (arriba).

- **Transferencia interna.** Un valor movido entre dos de tus brókers dentro del período reparte su resultado: la fila del bróker emisor responde por las unidades hasta que llegan, la del bróker receptor desde su llegada, y el total no cambia. Una transferencia que ya está en tránsito en $t_0$, o que sigue en tránsito en $t_1$, conserva los valores límite simples ([§7](../period-contribution.md#7-period-contribution)).
- **Valores desconocidos.** Una posición mantenida en un límite cuya ganancia/pérdida no realizada es desconocida allí —un tipo de cambio faltante, un coste incompleto— tiene un $\Delta\mathrm{UGL}(a,b)$ desconocido, nunca el lado conocido menos cero.

La rentabilidad anualizada del período limita el inicio de su ventana al más tardío entre el inicio solicitado y la fecha del lote abierto más antiguo. Usa $|\mathrm{StartValue}|$ como base de anualización, recurriendo al coste base final para las posiciones abiertas a mitad del período. Véase [Rentabilidad neta anualizada](../net-annualized-return.md).

Una posición cerrada en el período —sin nada restante en $t_1$— se anualiza de forma distinta: sobre el coste histórico de las unidades que salieron de ella en el período —vendidas o movidas a otro bróker del ámbito— durante el tiempo que se mantuvo dentro de ella, desde el más tardío entre $t_0$ y su primera apertura hasta el día en que salieron sus últimas unidades. Su porcentaje del período mantiene $|\mathrm{StartValue}|$ como base. Véase [Rentabilidad neta anualizada — Posiciones cerradas en el período](../net-annualized-return.md#closed-in-period).

🔗 Véase **[Motor de cartera — §7 Contribución del período](../period-contribution.md#7-period-contribution)** para más detalles.

