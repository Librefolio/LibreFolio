# 📐 Contribución del período y P&L realizado

## 📐 7. Contribución del periodo {: #7-period-contribution }

Para el periodo $[t_0, t_1]$, por posición $(a,b)$:

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Conjunto de posiciones de contribución:

$$
\mathcal{P} = \text{posiciones con actividad de COMPRA/VENTA/AJUSTE/TRANSFERENCIA/RECOMPENSA o cantidad en los límites}
$$

$\mathrm{UGL}(a,b,t)$ es el estado de la posición de [§3](position-state.md#3-position-state) al final del día $t$, el que agrega la cartera ([§5](portfolio-aggregation.md#5-portfolio-aggregation)): la valoración de [§2](position-state.md#2-valuation-price) —una valoración derivada de una operación reexpresada mediante cualquier desdoblamiento posterior—, el coste base cuando el activo no tiene ninguna valoración, el tipo de cambio del propio $t$. Una posición no mantenida en $t$ cuenta 0. Una posición mantenida en $t$ cuyo $\mathrm{UGL}(a,b,t)$ es desconocido —sin tipo de cambio, un coste incompleto— hace que $\Delta\mathrm{UGL}(a,b)$ sea desconocido, nunca el lado conocido menos cero. Cuando todas las filas son conocidas, las filas suman el cambio de la cartera, el de las posiciones mantenidas —el P&L no realizado del periodo de [§5](portfolio-aggregation.md#two-unrealized-figures), excluidos los valores en tránsito:

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

La identidad también se cumple con el polvo: una fila y el estado de cartera de [§3](position-state.md#3-position-state) usan el mismo umbral, así que una posición que queda con $10^{-5}$ unidades o menos no se considera mantenida en ninguno de los dos lados —sin valor, sin P&L no realizado, en ninguna fila y no en $\Delta\mathrm{UGL}$. Su coste sale del coste base abierto sin venderse, por lo que no está ni en $\Delta\mathrm{UGL}$ ni en el P&L realizado: termina en el residuo del periodo (abajo).

**Transferencias internas.** $T(a,b)$ reparte el resultado de un valor trasladado entre dos brókers de $S$: cada bróker responde de su propio tramo. Para cada TRANSFERENCIA vinculada de $a$ desde el bróker $s$ al bróker $d$ que sale después de $t_0$ y llega en $t_1$ o antes, con $V$ el valor de las unidades trasladadas el día de llegada ([§3](position-state.md#3-position-state)) y $C$ el coste histórico que el fondo del emisor cedió por ellas ([§4](position-state.md#4-wac-iterative-update)):

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

El emisor responde de las unidades hasta que llegan, incluido el tránsito, y el receptor desde su llegada; los términos se cancelan, por lo que el total no cambia. Una transferencia ya en tránsito en $t_0$, todavía en tránsito en $t_1$, o con $V$ o $C$ desconocidos, no añade nada: se mantienen los valores en los límites.

??? example "Ejemplo: 10 unidades trasladadas del bróker A al bróker B"

    A tiene 10 unidades compradas a 80 ($C = 800$). El precio es 100 en $t_0$, 120 el día en que se trasladan a B ($V = 1{,}200$), 150 en $t_1$:

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1{,}000 - 800) + (1{,}200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1{,}500 - 800) - 0 - (1{,}200 - 800) = +300
    $$

    A responde de 100 → 120, B de 120 → 150: +500 en total, el $\Delta\mathrm{UGL}$ de la cartera ($700 - 200$). Sin $T$, A mostraría −200 y B +700.

El P&L período a nivel de cartera también expone un residuo:

$$
\mathrm{Other} =
\mathrm{PnL}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

Como el UGL no puede contener el resultado de cambio sobre el efectivo ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), Other se divide en el resultado de cambio de cada bróker durante el periodo y lo que queda:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \mathrm{Residual}
$$

Las comisiones e ingresos no asignados sin `asset_id` se agrupan por bróker como otros efectos del periodo, y lo mismo ocurre con $\mathrm{FXonCash}_b$: una fila por bróker que mantiene efectivo en moneda extranjera, mostrada cuando su resultado no es cero. Consulta [P&L período — efecto del tipo de cambio sobre el efectivo](period-pnl/other-effects.md#fx-on-cash).

Cuando todas las filas son conocidas, las filas y los otros efectos del periodo cierran juntos $\mathrm{PnL}_{period}$. Dado que las filas se valoran igual que la cartera, el residuo no contiene diferencias de valoración entre ellas, solo lo que ninguna posición contiene: lo que viaja entre dos brókers, el coste de un cambio de divisas, una enajenación excluida del P&L realizado, el coste del polvo.

??? example "Ejemplo: una venta que deja 0.00001 unidades"

    Se compran 10 unidades a 100,000 antes del periodo, y el precio es 100,000 en $t_0$: el NAV es 1,000,000 y el P&L no realizado es 0. Dentro del periodo, se venden 9.99999 unidades a 120,000 por 1,199,998.80: el P&L realizado es $9.99999 \times 20{,}000 = 199{,}999.80$, y quedan 0.00001 unidades; el precio también es 120,000 en $t_1$, así que valen 1.20 con un coste de 1.00. Son polvo: no están en ninguna fila ni en el NAV, por lo que el $\Delta\mathrm{UGL}$ de la fila y el de la cartera son ambos 0, y el NAV en $t_1$ es el efectivo de la venta. $\mathrm{PnL}_{period} = 1{,}199{,}998.80 - 1{,}000{,}000 = 199{,}998.80$, y

    $$
    \mathrm{Other} = 199{,}998.80 - 0 - 199{,}999.80 = -1.00
    $$

    el coste del polvo. Valorado en el NAV, el polvo habría puesto $1.20 - 1.00 = 0.20$ en el $\Delta\mathrm{UGL}$ de la cartera que ninguna fila tenía.

---

## 📐 8. P&L realizado {: #8-realized-gain-loss }

En una enajenación de $|q_s|$ unidades de la posición $(a,b)$ en la fecha $t$ —una VENTA, o un AJUSTE saliente no vinculado a un desdoblamiento:

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

$P$ es el importe por el que salen las unidades, en su moneda $c_P$: el producto de una VENTA, en la moneda de su efectivo; $0$ para un AJUSTE saliente, que no tiene valor sea cual sea el coste base que tenga la fila ([Ajustes salientes](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)), por lo que realiza $-C$. $w_{\text{pre}}$ es el PMC en $C^*$ **antes** de la reducción del fondo (el mismo valor que usa la regla de VENTA del modelo de tres fondos anterior): las unidades salen a su coste histórico, sin conversión en $t$, mientras que $P$ convierte en $t$. Una enajenación cuyo $P$ no se puede convertir, o que procede de una posición cuyo coste está incompleto, queda excluida del P&L realizado.

Un AJUSTE saliente no mueve efectivo, así que ningún fondo de [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) cambia, y tampoco ningún capital: la línea base de capital no se mueve ([Capital depositado — Ajustes salientes](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).

