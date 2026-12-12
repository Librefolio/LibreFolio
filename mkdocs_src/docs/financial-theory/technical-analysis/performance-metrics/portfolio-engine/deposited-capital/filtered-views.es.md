# 🔍 Vistas filtradas {: #filtered-views }

En una vista que contiene solo algunos brókers, un tramo de TRANSFER cuyo otro tramo queda fuera de $S$ — o falta, o nunca estuvo vinculado — no puede formar un par interno.

- **Valores.** El tramo es capital en especie a valor de mercado en su propia fecha, según la proporción de ese bróker: $+\mathrm{MV}$ para los valores recibidos, $-\mathrm{MV}$ para los valores enviados. Un valor sin ningún precio se contabiliza a coste, como en [Casos especiales](broker-lines.md#special-cases); uno que no pueda valorarse ese día no computa.
- **Capital, no resultado.** A diferencia de un flujo interno, el tramo mueve el CapitalBaseline de la vista, por lo que el TotalPnL, el ROI, el TWRR y el MWRR de la vista lo tratan como capital, igual que un ADJUSTMENT en especie.
- **Efectivo.** Un tramo de CASH\_TRANSFER o FX\_CONVERSION en la misma posición es efectivo externo por su importe, como un depósito o un retiro. Mueve las [bolsas de efectivo](../cash-pools.md#three-pool-cash-model) igual que lo haría ese depósito o retiro, de modo que la distribución del efectivo de la vista y la financiación de sus compras posteriores lo acompañan.

Cuando se elimina el bróker que tiene el otro tramo, el tramo restante pasa a ser lo que deja la división del par. Los valores pasan a ser un ADJUSTMENT.

- Un tramo recibido es capital en especie a coste cuando tiene un coste base ([Qué cuenta](index.md#what-counts)).
- Un tramo enviado es un ADJUSTMENT saliente sin valor, que realiza el coste de sus unidades como pérdida ([Ajustes salientes](outgoing-adjustments.md#outgoing-adjustments)).
- El efectivo pasa a ser un DEPOSIT o un WITHDRAWAL.

Las filas convertidas siguen las mismas reglas en todas las vistas, incluida la vista completa.

??? info "Datos de una versión anterior"

    Un bróker eliminado por una versión anterior podía dejar el otro tramo de un par sin su compañero. LibreFolio convierte ese tramo al iniciarse, del mismo modo que lo hace hoy una eliminación.

Comparación de la vista propia de un bróker con la vista combinada:

- **El receptor por sí solo coincide con su línea combinada.** En la vista propia de $B$, los valores recibidos son capital a su valor de mercado en $t_{arr}$, que es la $X$ de la vista combinada.
    - Esto se cumple con proporciones iguales y un precio que ambas vistas pueden ver: un precio que proviene solo de operaciones en $A$ no es visible en la vista propia de $B$.
- **El remitente por sí solo pierde los movimientos en tránsito.** En la vista propia de $A$, su capital cae el día de salida en $s_A \cdot V(t_{dep})$, mientras que en la vista combinada el valor permanece con $A$ hasta que llega.

Escribiendo $\mathrm{PnL}_A^{(S)}$ para la línea de $A$ en la vista de alcance $S$, a partir del día de salida:

$$
\mathrm{PnL}_A^{(A)}(t) = \mathrm{PnL}_A^{(A,B)}(t) - s_A\bigl[V(\min(t, t_{arr})) - V(t_{dep})\bigr]
$$

---

## 🔗 Relacionados

- 🔀 [Transferencias en las líneas del bróker](broker-lines.md) — una transferencia entre dos brókers seleccionados mueve capital, no beneficio
- 💸 [Capital depositado y PnL total](index.md) — qué cuenta como capital
- 📊 [Modelo de efectivo de tres bolsas](../cash-pools.md) — adónde va el efectivo externo
