# 📐 Agregación de la cartera {: #5-portfolio-aggregation }

*§5 del modelo del [Motor de cartera](index.md).*

$$
\mathrm{MV}(t) = \sum_{(a,b) \in S} \mathrm{MV}(a,b,t)
$$

$$
\mathrm{NAV}(t) = \mathrm{MV}(t) + \mathrm{Cash}(t) + \mathrm{InTransit}(t)
$$

$$
\mathrm{Book}(t) = \mathrm{OCB}(t) + \mathrm{Cash}(t) + \mathrm{InTransitBook}(t)
$$

$$
\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)
$$

$\mathrm{MV}(t)$ y $\mathrm{OCB}(t)$ recorren las posiciones mantenidas en $t$ ([§3](position-state.md#3-position-state)): el polvo, en el umbral o por debajo de él, no está en ninguno de los dos, por lo que no está ni en el NAV ni en el valor contable.

$\mathrm{Cash}(t)$ es el efectivo de cada bróker, mantenido en las monedas en que se registró y valorado al tipo de cambio de $t$:

$$
\mathrm{Cash}(t) = \sum_{b \in S} \sum_{c} N_{b,c}(t) \cdot \mathrm{fx}(c, C^*, t)
$$

donde $N_{b,c}(t)$ es el saldo del bróker $b$ en la moneda $c$ después de sus movimientos con fecha en $t$ o antes, escalado por la [participación de propiedad](../../../../user/brokers/sharing.md) del bróker. $\mathrm{fx}(c, C^*, t)$ es el último tipo de cambio en $t$ o antes ($1$ para $c = C^*$).

El mismo término está en el NAV y en el valor contable, por lo que el efecto del tipo de cambio sobre el efectivo se cancela en el UGL: se registra como un resultado de cambio ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)) y pertenece al P&L total.

## 🔀 Dos cifras no realizadas {: #two-unrealized-figures }

$\mathrm{InTransit}(t)$ e $\mathrm{InTransitBook}(t)$ contienen el mismo efectivo en tránsito, y los valores que viajan entre dos brókers de $S$ a valor de mercado, $\mathrm{MV}^{\mathrm{tr}}(t)$, en el primero, y a coste histórico, $\mathrm{CB}^{\mathrm{tr}}(t)$, en el segundo. El efectivo se cancela, así que, con $\mathrm{OCB}(t)$ el coste base de las posiciones mantenidas ([§3](position-state.md#3-position-state)):

$$
\mathrm{UGL}(t) = \bigl[\mathrm{MV}(t) - \mathrm{OCB}(t)\bigr] + \bigl[\mathrm{MV}^{\mathrm{tr}}(t) - \mathrm{CB}^{\mathrm{tr}}(t)\bigr]
$$

El motor informa de dos cifras no realizadas:

| Cifra | Definición | Dónde aparece |
|--------|-----------|----------------|
| P&L no realizado de la cartera | $\mathrm{UGL}(t) = \mathrm{NAV}(t) - \mathrm{Book}(t)$, incluidos los valores en tránsito | `unrealized_gain_loss` del resumen y de los puntos de historial del informe de cartera (`POST /portfolio/report`) y de los resúmenes de cartera y de bróker de la exportación IA; [Valor contable — P&L no realizado](book-value.md) |
| P&L no realizado del periodo | $\mathrm{MV}(t) - \mathrm{OCB}(t)$ en cada límite del periodo, solo posiciones mantenidas | `period_unrealized_gain_loss_start`, `_end`, `_delta` y su desglose por moneda; la **variación no realizada** del panel; el $\Delta\mathrm{UGL}$ de [P&L período](period-pnl/index.md) y las filas por posición de [§7](period-contribution.md#7-period-contribution) |

Solo difieren por los valores en tránsito: en un día en que no viaja ninguno, son iguales. Un valor en tránsito en un límite del periodo está en el NAV, y por tanto en el P&L período, pero no en el estado de ninguna posición: su parte del resultado está en el residuo de [§7](period-contribution.md#7-period-contribution), no en $\Delta\mathrm{UGL}$.

## 🏦 El bróker completo {: #whole-broker }

Cada importe del bróker $b$ —sus cantidades, efectivo y flujos— se cuenta según la [participación de propiedad](../../../../user/brokers/sharing.md) del bróker $b$, $s_b$: la participación de un propietario, $1$ para un editor o un lector.

La vista de **bróker completo**, pensada para la página del bróker, fija $s_b = 1$ para cada bróker, como lo ve un editor, sea cual sea la participación del usuario. El panel conserva la participación del propietario.

!!! example "Un bróker participado al 30 %"

    Un bróker que vale 10 000 € participado al 30 % equivale a 3 000 € en el panel y 10 000 € completo. Participado al 0 %, equivale a 0 € y 10 000 €.

Para un único bróker, los ratios son los mismos en ambas vistas: cada flujo y cada valor se multiplica por la misma constante $s_b$, que se cancela en TWRR, MWRR, ROI simple, los pesos y los porcentajes del periodo. Solo cambian los importes.

