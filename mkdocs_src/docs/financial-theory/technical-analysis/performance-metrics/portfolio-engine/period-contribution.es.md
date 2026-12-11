# 📐 Contribución del periodo y ganancia/pérdida realizada

## 📐 Contribución del periodo {: #7-period-contribution }

*§7 del modelo del [Motor de cartera](index.md).*

Para el periodo $[t_0, t_1]$, por posición $(a,b)$:

$$
\Delta\mathrm{UGL}(a,b) = \mathrm{UGL}(a,b,t_1) - \mathrm{UGL}(a,b,t_0) + T(a,b)
$$

$$
\mathrm{PnL}(a,b) = \Delta\mathrm{UGL}(a,b) + \mathrm{Realized}(a,b) + \mathrm{Income}(a,b) - \mathrm{FeesTaxes}(a,b)
$$

Conjunto de posiciones de la contribución:

$$
\mathcal{P} = \text{posiciones con actividad BUY/SELL/ADJUSTMENT/TRANSFER/REWARD o cantidad en el límite}
$$

$\mathrm{UGL}(a,b,t)$ es el estado de la posición de [§3](position-state.md#3-position-state) al final del día $t$, el que agrega la cartera ([§5](portfolio-aggregation.md#5-portfolio-aggregation)). Utiliza el precio de valoración de [§2](position-state.md#2-valuation-price) (un precio de valoración derivado de operaciones, reexpresado tras cualquier desdoblamiento posterior), el coste base cuando el activo no tiene ningún precio de valoración y el tipo de cambio del propio $t$.

- Una posición que no se mantiene en $t$ cuenta como 0.
- Una posición mantenida en $t$ cuyo $\mathrm{UGL}(a,b,t)$ sea desconocido —sin tipo de cambio, con un coste incompleto— hace que $\Delta\mathrm{UGL}(a,b)$ sea desconocido, nunca el lado conocido menos cero.

Cuando se conocen todas las filas, las filas suman el cambio de las posiciones mantenidas: el P&L no realizado del periodo de [§5](portfolio-aggregation.md#two-unrealized-figures), excluidos los valores en tránsito:

$$
\sum_{(a,b) \in \mathcal{P}} \Delta\mathrm{UGL}(a,b) = \Delta\mathrm{UGL} = \bigl[\mathrm{MV}(t_1) - \mathrm{OCB}(t_1)\bigr] - \bigl[\mathrm{MV}(t_0) - \mathrm{OCB}(t_0)\bigr]
$$

La identidad también se cumple con los residuos mínimos. Una fila y el estado de la cartera de [§3](position-state.md#3-position-state) usan el mismo umbral, por lo que una posición que queda con $10^{-5}$ unidades o menos no se considera mantenida en ninguno de los dos lados: sin valor, sin P&L no realizado, no aparece en ninguna fila ni en $\Delta\mathrm{UGL}$.

Su coste sale del coste base abierto sin que se venda, por lo que termina en el residual del periodo (más abajo).

**Transferencias internas.** $T(a,b)$ reparte el resultado de un valor movido entre dos brókers de $S$: cada bróker responde por su propio tramo.

Cuenta cada TRANSFER vinculada de $a$ desde el bróker $s$ al bróker $d$ que parte después de $t_0$ y llega en o antes de $t_1$. $V$ es el valor de las unidades movidas el día de llegada ([§3](position-state.md#3-position-state)), y $C$ el coste histórico que el pool del remitente cedió por ellas ([§4](position-state.md#4-wac-iterative-update)):

$$
T(a,s) \mathrel{+}= V - C, \qquad T(a,d) \mathrel{-}= V - C
$$

El remitente responde por las unidades hasta que llegan, incluido el tránsito, y el receptor desde su llegada; los términos se cancelan, por lo que el total no cambia. Una transferencia que ya está en tránsito en $t_0$, que sigue en tránsito en $t_1$, o con $V$ o $C$ desconocidos no añade nada: los valores de frontera se mantienen.

??? example "Ejemplo: 10 unidades movidas del bróker A al bróker B"

    A tiene 10 unidades compradas a 80 ($C = 800$). El precio es 100 en $t_0$, 120 el día en que se mueven a B ($V = 1{,}200$) y 150 en $t_1$:

    $$
    \Delta\mathrm{UGL}(a,A) = 0 - (1{,}000 - 800) + (1{,}200 - 800) = +200
    $$

    $$
    \Delta\mathrm{UGL}(a,B) = (1{,}500 - 800) - 0 - (1{,}200 - 800) = +300
    $$

    A responde por 100 → 120, B por 120 → 150: +500 en total, el $\Delta\mathrm{UGL}$ de la cartera ($700 - 200$). Sin $T$, A mostraría −200 y B +700.

El P&L período a nivel de cartera también expone un residual:

$$
\mathrm{Other} =
\mathrm{PnL}_{period} - \Delta\mathrm{UGL} - \mathrm{Realized} - \mathrm{Income} + \mathrm{FeesTaxes}
$$

El UGL no puede contener el resultado de cambio sobre el efectivo ([§5](portfolio-aggregation.md#5-portfolio-aggregation)), ni la ganancia de los valores que cruzaron el límite de la vista a valor de mercado. Por lo tanto, Other se divide en el resultado de cambio sobre el efectivo de cada bróker, las transferencias a valor de mercado de cada bróker y lo que queda:

$$
\mathrm{Other} = \sum_{b \in S} \mathrm{FXonCash}_b + \sum_{b \in S} \mathrm{TMV}_b + \mathrm{Residual}
$$

Ambos se muestran por bróker entre los [otros efectos del periodo](period-pnl/other-effects.md), junto con las comisiones e ingresos que no tienen `asset_id`; la fila de un bróker aparece cuando su resultado no es cero.

Cuando se conocen todas las filas, las filas y los otros efectos del periodo cierran conjuntamente $\mathrm{PnL}_{period}$.

Las filas se valoran igual que la cartera, por lo que el residual no recoge ninguna diferencia de valoración entre ellas. Solo recoge lo que ninguna posición recoge: lo que viaja entre dos brókers, el coste de un cambio de divisas, una enajenación excluida de Realized y el coste de los residuos mínimos.

??? example "Ejemplo: una venta que deja 0.00001 unidades"

    Se compran 10 unidades a 100,000 antes del periodo, y el precio es 100,000 en $t_0$: el NAV es 1,000,000 y el P&L no realizado, 0.

    Dentro del periodo, se venden 9.99999 unidades a 120,000 por 1,199,998.80: Realized es $9.99999 \times 20{,}000 = 199{,}999.80$. Las 0.00001 unidades restantes valen 1.20 en $t_1$, con un coste de 1.00.

    Son residuos mínimos: no aparecen en ninguna fila ni en el NAV, por lo que el $\Delta\mathrm{UGL}$ de la fila y el de la cartera son ambos 0, y el NAV en $t_1$ es el efectivo de la venta. $\mathrm{PnL}_{period} = 1{,}199{,}998.80 - 1{,}000{,}000 = 199{,}998.80$, y

    $$
    \mathrm{Other} = 199{,}998.80 - 0 - 199{,}999.80 = -1.00
    $$

    el coste del residuo mínimo. Si se valorara en el NAV, el residuo mínimo habría aportado $1.20 - 1.00 = 0.20$ al $\Delta\mathrm{UGL}$ de la cartera que ninguna fila tenía.

---

## 📐 Ganancia/Pérdida realizada {: #8-realized-gain-loss }

*§8 del modelo del [Motor de cartera](index.md).*

En una enajenación de $|q_s|$ unidades de la posición $(a,b)$ en la fecha $t$ —una SELL, o un ADJUSTMENT saliente no vinculado a un desdoblamiento—:

$$
C = |q_s| \cdot w_{\text{pre}}(a,b)
$$

$$
\mathrm{Realized} = P \cdot \mathrm{fx}(c_P, C^*, t) - C
$$

- $P$ es aquello por lo que salen las unidades, en su divisa $c_P$: el producto de una SELL, en la divisa de su efectivo. Un ADJUSTMENT saliente no tiene valor, sea cual sea el coste base que tenga la fila, por lo que $P = 0$ y realiza $-C$ ([Ajustes salientes](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).
- $w_{\text{pre}}$ es el PMC en $C^*$ **antes** de la reducción del pool, el mismo valor que utiliza la [regla de venta de los pools de efectivo](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w). Las unidades salen a su coste histórico, sin conversión en $t$, mientras que $P$ se convierte en $t$.
- Una enajenación cuyo $P$ no se pueda convertir, o que proceda de una posición cuyo coste esté incompleto, queda excluida de Realized.

Un ADJUSTMENT saliente no mueve efectivo, por lo que no cambia ningún pool de [§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w) ni tampoco el capital: la línea base del capital no se mueve ([Capital depositado — Ajustes salientes](deposited-capital/outgoing-adjustments.md#outgoing-adjustments)).
