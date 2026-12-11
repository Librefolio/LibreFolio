# 🔍 Vistas filtradas

En una vista con solo algunos brókeres, una pata de TRANSFER cuya otra pata está fuera de $S$ —o falta, o nunca se vinculó— no puede formar una pareja interna. Es capital en especie a valor de mercado en su propia fecha: $+\mathrm{MV}$ para los valores recibidos, $-\mathrm{MV}$ para los valores enviados, con la participación de ese bróker —a coste para un título sin ningún precio, como arriba— y nada si el título no se puede valorar ese día. A diferencia de un flujo interno, mueve el CapitalBaseline de la vista, así que el TotalPnL, ROI, TWRR y MWRR de la vista lo tratan como capital, igual que un ADJUSTMENT en especie. Una pata de CASH\_TRANSFER o FX\_CONVERSION en la misma posición es efectivo externo por su importe, como un depósito o un retiro, y mueve los [pools de efectivo](../cash-pools.md#three-pool-cash-model) como lo haría ese depósito o retiro: el reparto del efectivo de la vista entre capital aportado y rendimientos generados, y la financiación de sus compras posteriores, lo siguen.

Cuando se elimina el bróker que mantiene la otra pata, la pata restante pasa a ser lo que deja una separación de la pareja, y las patas que las versiones anteriores dejaron atrás se convierten de la misma forma al inicio: los valores se convierten en un ADJUSTMENT —una pata recibida es capital en especie a coste cuando tiene un coste base (tabla anterior), ya no a valor de mercado; una pata enviada es un ADJUSTMENT saliente sin valor, que realiza el coste de sus unidades como pérdida ([Ajustes salientes](outgoing-adjustments.md#outgoing-adjustments))— y el efectivo en un DEPOSIT o un WITHDRAWAL. Las filas convertidas siguen las mismas reglas en todas las vistas, incluida la completa.

Comparación de la vista propia de un bróker con la vista combinada:

- **El receptor por sí solo coincide con su línea combinada.** En la vista propia de $B$, los valores recibidos son capital a su valor de mercado en $t_{arr}$, que es el $X$ de la vista combinada. Esto se cumple con participaciones iguales y un precio que ambas vistas pueden ver: un precio que proviene solo de operaciones en $A$ no es visible en la vista propia de $B$.
- **El remitente por sí solo pierde las variaciones en tránsito.** En la vista propia de $A$, su capital cae el día de salida en $s_A \cdot V(t_{dep})$, mientras que en la vista combinada el valor permanece con $A$ hasta que llega.

Escribiendo $\mathrm{PnL}_A^{(S)}$ para la línea de $A$ en la vista del ámbito $S$, desde el día de salida en adelante:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$
