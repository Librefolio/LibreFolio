# 📤 Ajustes salientes {: #outgoing-adjustments }

Un ADJUSTMENT que elimina $|q|$ unidades del activo $a$ del bróker $b$ en la fecha $d$ **no tiene valor**, sea cual sea el coste base que tenga la fila: solo reduce la cantidad. Las unidades pueden cederse, enviarse a una cuenta que LibreFolio no rastrea o eliminarse por una corrección.

La posición cede el coste histórico de esas unidades, a su [precio medio de compra (PMC)](../../weighted-average-cost.md) antes del ajuste, cada compra al tipo de su propia fecha, y no vuelve nada:

$$
C = s_b \cdot |q| \cdot w_{\text{pre}}(a,b)
$$

$$
\Delta\mathrm{CapitalBaseline}(d) = 0, \qquad \mathrm{Realized} = -C
$$

$s_b$ es la [participación](../../../../../user/brokers/sharing.md) del bróker.

- **Capital.** No sale nada de la base de capital, ni del capital de la línea del bróker $b$. No se mueve efectivo, así que los [pools de efectivo](../cash-pools.md#three-pool-cash-model) no cambian.
- **Realizado.** $-C$ cuenta en la ganancia o pérdida realizada del período y en la contribución de la posición ([P&L período](../period-pnl/index.md)), y se deja fuera, como una venta, cuando el coste de la posición está incompleto. El precio medio de compra de las unidades restantes no cambia.
- **Rendimientos.** TWRR y MWRR toman sus flujos de los cambios de la base de capital, así que el ajuste no es un flujo: el valor de las unidades sale del NAV, y la rentabilidad del día lo lee como una pérdida.

Un ADJUSTMENT vinculado a un desdoblamiento es la excepción ([Qué cuenta](index.md#what-counts)): solo reescala la cantidad. Las unidades que salen por dinero son una SELL.

!!! example "Dos acciones cedidas"

    Divisa de informe EUR, participación del 100 %. Un depósito de 500 € compra 10 acciones a 50 €; el precio sube a 80 €. Un ADJUSTMENT de −2 acciones cede dos, con el precio sin cambios ese día: $C = 2 \times 50 = 100$.

    | Momento | NAV | CapitalBaseline | TotalPnL | Realizado |
    |--------|-----|-----------------|----------|----------|
    | Antes del ajuste | 800 | 500 | +300 | 0 |
    | Después del ajuste | 640 | 500 | +140 | −100 |

    Las 8 acciones restantes mantienen un precio medio de compra de 50 €, por lo que su ganancia no realizada es $8 \times (80 - 50) = 240$, y $-100 + 240 = +140$. El flujo del día es 0, por lo que la TWRR lee $640 / 800 - 1 = -20\%$ ese día.

