# 💸 Costes y métricas netas {: #costs-and-net-metrics }

Las comisiones y los impuestos (`FEE`, `TAX`) vinculados a un activo se asignan a los lotes mediante una **escalera determinista de emparejamiento de operaciones**, y luego se restan para producir cifras **netas** junto a las brutas.

## 🧭 Asignación determinista de costes

```mermaid
flowchart TD
    C["Una FEE o TAX del activo"] --> L{"¿Vinculada a una fila?"}
    L -->|"a una compra o venta"| T["Los lotes que esa operación<br>abrió o cerró"]
    L -->|"a un dividendo o interés"| I["Los lotes que devengaron<br>el ingreso, a prorrata"]
    L -->|"no"| P["Grupo de costes del día:<br>escalera de emparejamiento abajo"]
```

Un **cargo vinculado** — una comisión o un impuesto que vinculaste a la compra o a la venta por la que se pagó — va directamente a los lotes que abrió o cerró esa operación, sea cual sea su fecha. Una comisión sobre la compra de la mañana permanece en el lote de la mañana; un impuesto sobre plusvalías registrado tres días después de una venta recae sobre los lotes que cerró esa venta.

El vínculo hace que el destino sea seguro: el cargo nunca se comparte con las demás operaciones de su día. Un cargo vinculado cuya operación queda fuera del análisis (después de su fecha final) permanece sin asignar, como coste huérfano con su propio aviso, hasta que la operación entre en el análisis.

Una comisión o un impuesto vinculado a un **dividendo o a un interés** — una comisión de cobro, una retención — sigue a ese ingreso. Se reparte entre los lotes que lo devengaron, los lotes abiertos el día anterior al ingreso, en proporción a sus cantidades, exactamente igual que el [propio ingreso](income-allocation.md#income-allocation-across-lots).

- Cuando ningún lote devengó el ingreso, el cargo vinculado permanece como coste huérfano junto a dicho ingreso, con su propio aviso.
- Cuando el ingreso es posterior al final del análisis, el cargo espera, como sucede con una operación.

!!! example "Un dividendo y su comisión de cobro"

    Un dividendo de 50 € con el lote A manteniendo 10 unidades y el lote B 30 el día anterior da a A 12,50 € y a B 37,50 €. Una comisión de cobro de 1 €
    vinculada a él da a A 0,25 € y a B 0,75 €, incluso cuando una compra del mismo día abrió un tercer lote.

Un cargo vinculado nunca entra en el coste base de la compra por la que se pagó. El coste del lote, el precio medio y el P&L bruto siguen siendo lo que se compró; el cargo se lista entre las comisiones o impuestos del lote ($\text{Fees}_i$, $\text{Taxes}_i$ en
[Bruto frente a neto](#gross-vs-net)), de modo que solo cambian las cifras netas.

Una comisión de 9 € sobre una compra de 10 unidades por 500 € da un lote que costó 500 € (50 € por unidad) y soporta 9 € de
comisiones.

Los demás cargos forman un grupo de costes (mismo bróker, mismo día, mismo tipo, misma moneda), que se empareja con el primer destino no vacío en este orden:

| Coste | Orden de emparejamiento |
|------|----------------|
| `FEE` | operaciones del mismo día → operaciones del día anterior → posiciones abiertas → huérfano de activo |
| `TAX` | ingresos del mismo día → operaciones del mismo día → ingresos del día anterior → operaciones del día anterior → posiciones abiertas → huérfano de activo |

Dentro de una operación emparejada, el coste **pasa exactamente a los lotes que tocó esa operación** — el coste de una compra recae sobre el lote que abrió, el de una venta sobre los lotes que consumió según el método en pantalla —, de modo que la atribución de costes nunca contradice el propio emparejamiento. Los importes se convierten a la moneda objetivo y se almacenan como magnitudes positivas.

!!! tip "Conservación"

    Por grupo, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. Un coste que no encuentra
    ningún lote elegible (p. ej., una comisión registrada después de que la posición se cerrara por completo) se convierte en **coste huérfano
    a nivel de activo** en lugar de descartarse o forzarse sobre un lote no relacionado.

## ⚖️ Bruto frente a neto {: #gross-vs-net }

Con los costes atribuidos por lote, LibreFolio informa tanto del rendimiento bruto como del neto:

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

donde $\text{TotalPnL}_i$ ya **incluye** los ingresos (P&L de mercado + P&L realizado + ingresos del activo). La serie de historial de valor por lote informa en cambio un P&L neto *solo de capital*, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$, que **excluye** los ingresos — cada línea neta refleja su propia contraparte bruta menos los costes.

La rentabilidad anualizada del lote usa la rentabilidad **neta**, no la bruta:

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

con $d_i$ desde la fecha de apertura hasta la fecha de cierre para los lotes cerrados, o hasta la fecha final del análisis para los lotes abiertos. Las ventanas inferiores a 30 días no devuelven ningún valor anualizado; véase [Rentabilidad anualizada neta](../../portfolio-engine/net-annualized-return.md).

!!! example "Números canónicos"

    Compra 10×100, venta 4×120, precio actual 110, dividendo 50, comisiones 8, impuestos 5:
    P&L total bruto $= 60 + 80 + 50 = 190$; P&L total neto $= 190 - 13 = 177$; sobre un valor de apertura de 1.000, eso es una
    rentabilidad total bruta del **19%** frente a una neta del **17,7 %**.

Los costes con `asset_id = null` **no** forman parte de esta vista a nivel de lote — son de nivel de cartera y los gestiona
el [Portfolio Engine](../../portfolio-engine/roi.md). Véase
[Comisiones e impuestos](../../../../instruments/transaction-types/fee.md) para la teoría a nivel de instrumento.

