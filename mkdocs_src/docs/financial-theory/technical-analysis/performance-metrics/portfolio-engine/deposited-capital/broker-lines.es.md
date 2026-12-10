# 🔀 Transferencias internas en las líneas de bróker {: #internal-transfers-broker-lines }

Con dos o más brókeres en el ámbito, el [gráfico de P&L](../../../../../user/dashboard/charts/pnl.md#pnl-line) dibuja una línea por bróker. Cada bróker $b \in S$ tiene su propio NAV, capital y P&L:

$$
\mathrm{PnL}_b(t) = \mathrm{NAV}_b(t) - C_b(t)
$$

$$
\mathrm{NAV}_b(t) = \mathrm{MV}_b(t) + \mathrm{Cash}_b(t) + \mathrm{InTransit}_b(t)
$$

$$
C_b(t) = \sum_{\tau \leq t}\mathrm{ExternalCashFlow}_b(\tau) + \sum_{\tau \leq t}\mathrm{InKindCapital}_b(\tau) + \sum_{\tau \leq t}\mathrm{Internal}_b(\tau)
$$

$\mathrm{InTransit}_b$ es el valor en tránsito que salió de $b$, y $\mathrm{Internal}_b$ es el lado de $b$ de las transferencias internas descritas abajo. Dado que $\sum_b \mathrm{NAV}_b = \mathrm{NAV}$ y los flujos internos se cancelan cada día, las líneas suman las cifras del ámbito:

$$
\sum_{b \in S}\mathrm{Internal}_b(t) = 0
\quad\Rightarrow\quad
\sum_{b \in S} C_b(t) = \mathrm{CapitalBaseline}(t),
\qquad
\sum_{b \in S}\mathrm{PnL}_b(t) = \mathrm{TotalPnL}(t)
$$

La línea de un bróker es, por tanto, el P&L obtenido mientras el valor estaba en ese bróker, o viajando desde él. No es la ganancia no realizada de las posiciones que mantiene el bróker.

## 📐 El flujo interno

Una **pareja interna** es un CASH\_TRANSFER, FX\_CONVERSION o TRANSFER vinculado cuyas dos patas están ambas en $S$, en dos brókeres diferentes: el remitente $A$ (la pata que sale) y el receptor $B$ (la pata que entra). Produce un flujo, en el **día de llegada** $t_{arr}$, la fecha de la pata posterior:

$$
\mathrm{Internal}_A(t_{arr}) = -X,
\qquad
\mathrm{Internal}_B(t_{arr}) = +X,
\qquad
X = s_A \cdot V(t_{arr})
$$

$s_A$ es la [participación](../../../../../user/brokers/sharing.md) del remitente y $V(t_{arr})$ el valor completo que la llegada aporta a $B$ ese día, valorado exactamente como lo valora el NAV:

| Pareja | $V(t_{arr})$ |
|------|--------------|
| CASH\_TRANSFER | El importe recibido, convertido al tipo $\mathrm{fx}(c, C^*, t_{arr})$ |
| FX\_CONVERSION entre brókeres | La pata recibida, convertida de la misma forma: $-1{,}000$ USD en $A$ → $+900$ EUR en $B$ da $V = 900$ EUR, y el coste de la conversión permanece en la línea de $A$ |
| TRANSFER de valores | $\mathrm{MV}$ de la cantidad recibida al [precio de valoración](../position-state.md#2-valuation-price) de $t_{arr}$, el último precio conocido arrastrado si no hay ninguno ese día. Sin ningún precio en o antes de $t_{arr}$, el coste base que las unidades añaden a la posición de $B$ —el coste registrado en la pata de $B$, convertido en la fecha de esa pata—, ya que el NAV valora a coste una posición sin precio ([§3](../position-state.md#3-position-state)) |

Con participaciones iguales, $X$ es exactamente lo que la llegada añade a $\mathrm{NAV}_B$, así que ninguna línea salta. El $\mathrm{CapitalBaseline}$ del ámbito no se toca, porque un movimiento interno no es capital externo: NAV, CapitalBaseline, TotalPnL y sus velas, ROI, TWRR, MWRR y efectivo son los mismos que sin el flujo. Solo cambia el reparto de la base entre los brókeres.

## ✈️ Valor en tránsito

Cuando las patas caen en días distintos, el valor viaja desde el día de salida $t_{dep}$ hasta el día anterior a $t_{arr}$. Mientras tanto, forma parte de $\mathrm{InTransit}_A$, con la participación del remitente $s_A$, valorado cada día: el efectivo al tipo de cambio de ese día, los valores al precio de valoración de ese día (al coste registrado en la transferencia si el título no tiene ningún precio). No ocurre ningún flujo mientras el valor viaja, así que sus variaciones de precio y tipo de cambio permanecen en la línea de $A$, incluida la variación del propio día de llegada; la línea de $B$ parte del valor recibido.

Por ejemplo, $A$ recibe un depósito de 1.000 USD el día 0 a 0,90 EUR por USD ($C_A = 900$) y envía los dólares el día 1; $B$ los recibe el día 4. Con el tipo a 0,90, 0,91, 0,92, 0,93 en los días 1–4, la línea de $A$ marca 0, +10, +20, +30 y la de $B$ se mantiene en 0. El día 4, $X = 930$ y $C_A = 900 - 930 = -30$. Una vez llegados, los dólares son efectivo de $B$, revalorizado cada día, así que desde el día 5 la línea de $B$ se mueve con el tipo: a 0,94, marca +10.

## 🧩 Casos especiales

- **Participaciones diferentes.** $X$ usa $s_A$, como el valor en tránsito, mientras que la llegada añade $s_B \cdot V(t_{arr})$ a $\mathrm{NAV}_B$. La línea de $B$ conserva un escalón residual de $(s_B - s_A)\,V(t_{arr})$ el día de llegada, y TotalPnL muestra el mismo escalón, con o sin el flujo.
- **Valor desconocido el día de llegada.** Si $V(t_{arr})$ no se puede calcular —falta un tipo de cambio, o el título no tiene observación en o antes de $t_{arr}$ ($\operatorname{mark} = \varnothing$) y el coste en la pata de $B$ es desconocido (sin coste base, o con uno sin tipo de cambio), de modo que la llegada no añade nada al coste de la posición de $B$—, entonces $X = 0$. No se adivina nada: el salto permanece, y el valor del título aparece en la línea del bróker que lo mantiene desde su primer precio.
- **Ningún precio en absoluto.** Un título sin observación en o antes de $t_{arr}$ se mueve al coste que su llegada añade a la posición de $B$ —el coste registrado en la pata de $B$, el precio medio de compra del remitente cuando la transferencia se guarda con un coste base automático—, tanto si el coste de $B$ está completo como si no. Con el coste de $B$ completo, ese es el valor al que $\mathrm{NAV}_B$ toma las unidades, así que con participaciones iguales la línea de $B$ no salta. El coste no tiene por qué igualar el valor que las unidades tenían en $A$ antes de salir, el propio coste base de $A$ o nada cuando ese coste estaba incompleto; la diferencia acaba en la línea de $A$, y TotalPnL también la muestra. Con el coste de $B$ incompleto —$B$ ya mantenía unidades de coste desconocido—, la posición de $B$ no tiene valor en el NAV, que está incompleto: la línea de $B$ absorbe la brecha, su propio coste desconocido, y la línea de $A$ es la misma que con un coste completo en $B$.
- **Comisiones.** No forman parte de $X$. Una fila FEE de 5 registrada en el remitente, o los mismos 5 como brecha entre las patas ($-1{,}000$ enviados, $+995$ recibidos, así que $X = 995$), permanece en la línea de $A$ como una pérdida de 5.
- **Parejas en el mismo bróker.** Dos patas en el mismo bróker, como una conversión de divisa dentro de una cuenta, no necesitan flujo: el valor nunca sale de la línea.
- **Parejas de ADJUSTMENT.** No son parejas internas: cada pata sigue su propia regla (véase la tabla anterior). El capital del receptor aumenta por el coste que añade su pata; la pata del remitente no tiene valor, así que su capital no se mueve y realiza su precio medio de compra como pérdida ([Ajustes salientes](outgoing-adjustments.md#outgoing-adjustments)). Con la configuración del ejemplo de abajo y ambas patas el día 2, la pata receptora con un coste de 10: la línea de $A$ cae a $-100$ y la de $B$ marca $+20$, así que TotalPnL baja de $+20$ a $-80$. Para mover unidades entre dos brókeres sin esa pérdida, vincule los dos ajustes como una pareja TRANSFER.

## 🔍 Vistas filtradas

En una vista con solo algunos brókeres, una pata de TRANSFER cuya otra pata está fuera de $S$ —o falta, o nunca se vinculó— no puede formar una pareja interna. Es capital en especie a valor de mercado en su propia fecha: $+\mathrm{MV}$ para los valores recibidos, $-\mathrm{MV}$ para los valores enviados, con la participación de ese bróker —a coste para un título sin ningún precio, como arriba— y nada si el título no se puede valorar ese día. A diferencia de un flujo interno, mueve el CapitalBaseline de la vista, así que el TotalPnL, ROI, TWRR y MWRR de la vista lo tratan como capital, igual que un ADJUSTMENT en especie. Una pata de CASH\_TRANSFER o FX\_CONVERSION en la misma posición es efectivo externo por su importe, como un depósito o un retiro, y mueve los [pools de efectivo](../cash-pools.md#three-pool-cash-model) como lo haría ese depósito o retiro: el reparto del efectivo de la vista entre capital aportado y rendimientos generados, y la financiación de sus compras posteriores, lo siguen.

Cuando se elimina el bróker que mantiene la otra pata, la pata restante pasa a ser lo que deja una separación de la pareja, y las patas que las versiones anteriores dejaron atrás se convierten de la misma forma al inicio: los valores se convierten en un ADJUSTMENT —una pata recibida es capital en especie a coste cuando tiene un coste base (tabla anterior), ya no a valor de mercado; una pata enviada es un ADJUSTMENT saliente sin valor, que realiza el coste de sus unidades como pérdida ([Ajustes salientes](outgoing-adjustments.md#outgoing-adjustments))— y el efectivo en un DEPOSIT o un WITHDRAWAL. Las filas convertidas siguen las mismas reglas en todas las vistas, incluida la completa.

Comparación de la vista propia de un bróker con la vista combinada:

- **El receptor por sí solo coincide con su línea combinada.** En la vista propia de $B$, los valores recibidos son capital a su valor de mercado en $t_{arr}$, que es el $X$ de la vista combinada. Esto se cumple con participaciones iguales y un precio que ambas vistas pueden ver: un precio que proviene solo de operaciones en $A$ no es visible en la vista propia de $B$.
- **El remitente por sí solo pierde las variaciones en tránsito.** En la vista propia de $A$, su capital cae el día de salida en $s_A \cdot V(t_{dep})$, mientras que en la vista combinada el valor permanece con $A$ hasta que llega.

Escribiendo $\mathrm{PnL}_A^{(S)}$ para la línea de $A$ en la vista del ámbito $S$, desde el día de salida en adelante:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

## 📦 Ejemplo — Valores en tránsito

Todos los importes en EUR, participaciones del 100 %. $A$ recibe un depósito de 100 y compra 10 unidades a 10 el día 0. El precio es 10, 11, 12, 13, 14, 15 en los días 0–5. $A$ envía las 10 unidades el día 1, y $B$ las recibe el día 3.

**Vista combinada** (ambos brókeres en $S$):

| Día | Precio | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | TotalPnL |
|-----|-------|------------------|-------|------------------|------------------|-------|------------------|----------|
| 0 | 10 | 100 | 100 | 0 | 0 | 0 | 0 | 0 |
| 1 | 11 | 110 (en tránsito) | 100 | +10 | 0 | 0 | 0 | +10 |
| 2 | 12 | 120 (en tránsito) | 100 | +20 | 0 | 0 | 0 | +20 |
| 3 | 13 | 0 | −30 | +30 | 130 | 130 | 0 | +30 |
| 4 | 14 | 0 | −30 | +30 | 140 | 130 | +10 | +40 |
| 5 | 15 | 0 | −30 | +30 | 150 | 130 | +20 | +50 |

El día 3 el flujo $X = 10 \times 13 = 130$ mueve capital de $A$ a $B$. $A$ conserva los +30 obtenidos mientras las unidades estaban en $A$ o viajando (10 → 13), y $B$ gana desde 13 en adelante. $C_A$ se vuelve negativo porque $A$ transmitió más valor (130) que el capital que recibió (100): la diferencia es su ganancia. TotalPnL es el mismo con o sin el flujo; sin él, el día 3 la línea de $A$ caería a $0 - 100 = -100$ y la de $B$ saltaría a $130 - 0 = +130$.

**Vistas de un solo bróker**:

| Día | $B$ solo: $C_B$ | $B$ solo: $\mathrm{PnL}_B$ | $A$ solo: $C_A$ | $A$ solo: $\mathrm{PnL}_A$ |
|-----|------------------|-----------------------------|------------------|-----------------------------|
| 0 | — | — | 100 | 0 |
| 1 | — | — | −10 | +10 |
| 2 | — | — | −10 | +10 |
| 3 | 130 | 0 | −10 | +10 |
| 4 | 130 | +10 | −10 | +10 |
| 5 | 130 | +20 | −10 | +10 |

La vista propia de $B$ comienza en su primera transacción y coincide con $B$ en la vista combinada. En la vista propia de $A$, las unidades salen el día 1 a $10 \times 11 = 110$, así que $C_A = 100 - 110 = -10$ y la línea se mantiene en +10: el movimiento de 11 a 13 mientras viajaban no está incluido, y $+30 - (130 - 110) = +10$. Contada como ganancia o pérdida en lugar de capital, la misma transferencia pondría a $A$ solo en −100 desde el día 1 y a $B$ solo en +130 el día 3.

## 💶 Ejemplo — Efectivo entre dos brókeres

$A$ recibe un depósito de 5.000. Más tarde, $A$ envía 1.000 a $B$, ambas patas el mismo día.

| Caso | $\mathrm{NAV}_A$ | $C_A$ | $\mathrm{PnL}_A$ | $\mathrm{NAV}_B$ | $C_B$ | $\mathrm{PnL}_B$ | TotalPnL |
|------|------------------|-------|------------------|------------------|-------|------------------|----------|
| Tras el depósito | 5.000 | 5.000 | 0 | 0 | 0 | 0 | 0 |
| Tras la transferencia | 4.000 | 4.000 | 0 | 1.000 | 1.000 | 0 | 0 |
| $B$ recibe 995 (comisión 5) | 4.000 | 4.005 | −5 | 995 | 995 | 0 | −5 |
| $B$ participado al 50 % | 4.000 | 4.000 | 0 | 500 | 1.000 | −500 | −500 |
| Sin el flujo | 4.000 | 5.000 | −1.000 | 1.000 | 0 | +1.000 | 0 |

La última fila es la misma transferencia leída sin el flujo interno: el movimiento parece una pérdida para $A$ y una ganancia para $B$. Con $B$ participado al 50 %, el escalón de −500 es el residual $(s_B - s_A)\,V = (0.5 - 1) \times 1{,}000$, y TotalPnL también lo muestra.

