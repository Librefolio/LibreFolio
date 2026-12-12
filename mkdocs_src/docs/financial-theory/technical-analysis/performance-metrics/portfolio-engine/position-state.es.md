# 📐 Valoración y estado de la posición

## 📐 Precio de valoración {: #2-valuation-price }

*§2 del modelo del [Motor de cartera](index.md).*

$$
\operatorname{mark}(a,t)=
\begin{cases}
\text{MARKET}(a,t) & \text{cotización del sistema de activos del mismo día}\\
\operatorname{avg}(\text{TRADE}(a,t)) & \text{observaciones de COMPRA/VENTA del mismo día, o estimaciones de coste de transferencia}\\
\text{última observación antes de }t & \text{arrastrada (LOCF)}\\
\varnothing & \text{sin observación en o antes de }t
\end{cases}
$$

- El resolutor unificado es el único cerebro de valoración: `MARKET → TRADE_AVG → CARRIED → MISSING`.
- Las cotizaciones de mercado y las operaciones de COMPRA/VENTA son observaciones. Un AJUSTE nunca lo es, entrante o saliente, con o sin coste base: su coste base es un coste, no lo que valía el activo ese día.
- El coste de una TRANSFERENCIA entrante (su coste base por unidad, en la moneda del coste base) es una observación TRADE estimada. Solo cuenta mientras el activo no tenga, en ese día o antes, ninguna cotización de mercado y ninguna otra operación: ni COMPRA ni VENTA, ni AJUSTE, ni transferencia saliente. Otras transferencias entrantes no lo interrumpen.
- Esa estimación se arrastra hasta que una cotización u operación real la reemplace, y nunca prevalece sobre una: un valor cotizado trasladado entre brókers conserva su cotización arrastrada ([Coste de transferencia como estimación](price-resolution.md#transfer-cost-estimate)).
- `CARRIED` es última observación arrastrada. Lleva metadatos de obsolescencia `days_back`.
- `estimated=True` significa de origen TRADE. Una cotización MARKET arrastrada y obsoleta es obsoleta, no estimada.
- Las valoraciones permanecen en moneda nativa; cada consumidor convierte a $C^*$ en la fecha de valoración $t$.
- El FX del coste base queda fijado a la fecha de la transacción.
- El efectivo permanece en la moneda en que se registró, bróker por bróker, y se valora al tipo de cambio de $t$ ([§5](portfolio-aggregation.md#5-portfolio-aggregation)); cada movimiento de efectivo se sigue registrando, y cada flujo de efectivo externo entra en el capital, al tipo de cambio de su propia fecha.
- El PMC **nunca** se usa como precio de valoración. Una posición cuyo activo no tiene ninguna valoración ($\varnothing$) se cuenta en su lugar a su coste base, como una estimación declarada, no como un precio ([§3](#3-position-state)).

Consulta [Resolución de precios](price-resolution.md) para el contrato del resolutor y la semántica de calidad de datos.

---

## 📐 Estado de la posición {: #3-position-state }

*§3 del modelo del [Motor de cartera](index.md).*

Una posición $(a, b)$ se considera **mantenida** en $t$ cuando su cantidad está por encima del umbral de polvo $\varepsilon = 10^{-5}$ unidades: $q(a,b,t) > \varepsilon$. Para cada posición mantenida:

$$
\mathrm{MV}(a,b,t) =
\begin{cases}
\dfrac{q(a,b,t)}{qbq(a)}\cdot \operatorname{mark}(a,t)\cdot \mathrm{fx}\bigl(\mathrm{ccy}_{mark}, C^*, t\bigr) & \operatorname{mark}(a,t) \neq \varnothing\\
\mathrm{CB}(a,b,t) & \operatorname{mark}(a,t) = \varnothing \text{ y el coste de } (a,b) \text{ está completo}
\end{cases}
$$

$$
\mathrm{CB}(a,b,t) = q(a,b,t) \cdot w(a,b,t)
$$

$$
\mathrm{UGL}(a,b,t) = \mathrm{MV}(a,b,t) - \mathrm{CB}(a,b,t)
$$

Donde $w(a,b,t)$ es el [Precio medio de compra (PMC)](../weighted-average-cost.md) de la posición $(a,b)$ en la fecha $t$, mantenido en $C^*$ a tipos históricos ([§4](#4-wac-iterative-update)): el coste base no toma ningún tipo de cambio en $t$, por lo que, para un activo extranjero, el efecto del tipo de cambio forma parte de $\mathrm{UGL}$.

El segundo caso cubre un activo sin observación todavía: sin cotización, sin COMPRA ni VENTA y sin estimación de coste de transferencia en $t$ o antes. Una posición recibida mediante ajustes, o mediante transferencias sin coste base, es el caso habitual.

- **Valorada al coste.** La fuente de valoración es `ESTIMATED_AT_COST`: una estimación declarada, no un precio. No informa de ningún precio unitario y no se mueve con los tipos de cambio, así que su $\mathrm{UGL}$ es cero, sin efecto de precio ni efecto de tipo de cambio.
- **Día a día, sin mirar hacia delante.** Desde la primera observación en adelante, prevalece la valoración, incluso una antigua arrastrada.
- **Coste incompleto.** Una posición cuyo coste está incompleto ([§4](#4-wac-iterative-update)) no tiene valor de mercado en un día así (`MISSING`) y queda fuera de $\mathrm{MV}(t)$.

Por tanto, las fuentes de valoración se ordenan así: `MARKET_PRICE` > `LAST_TRADE_PRICE` > `ESTIMATED_AT_COST` > `MISSING` ([Resolución de precios](price-resolution.md)).

Una cantidad de $\varepsilon$ unidades o menos es **polvo** (dust), lo que puede dejar una venta de casi todas las unidades. No se considera mantenida: no tiene estado de posición, por lo que no tiene valor de mercado, ni coste base, ni porción de asignación, ni snapshot. El polvo sin valoración no hace que el día quede incompleto.

El mismo umbral decide qué posiciones abarcan las filas de Rendimiento ([§7](period-contribution.md#7-period-contribution)), de modo que la cartera y sus filas cuentan las mismas posiciones. A dónde va el coste del polvo se explica en [§7](period-contribution.md#7-period-contribution).

---

## 📐 Actualización iterativa del PMC {: #4-wac-iterative-update }

*§4 del modelo del [Motor de cartera](index.md).*

Se mantiene por posición $(a,b)$ con estado del fondo $(\hat{q}, \hat{c})$, y el coste $\hat{c}$ se conserva en $C^*$:

**Adquisición** (cantidad $> 0$, importe $P$ pagado en la moneda $c$ en la fecha $d$):

$$
\hat{q}_{\text{new}} = \hat{q} + q_{\text{tx}}, \quad
\hat{c}_{\text{new}} = \hat{c} + P \cdot \mathrm{fx}(c, C^*, d), \quad
w = \frac{\hat{c}_{\text{new}}}{\hat{q}_{\text{new}}}
$$

$P$ es el efectivo pagado por una COMPRA, o el coste base por unidad sobrescrito multiplicado por $q_{\text{tx}}$ para una TRANSFERENCIA o un AJUSTE; $\mathrm{fx}(C^*, C^*, d) = 1$.

Cuando no existe un tipo de cambio en $d$ o antes, o la adquisición no tiene coste base, la cantidad entra y el coste no. El coste de la posición se marca como incompleto en lugar de contar cero.

**Reducción** (cantidad $< 0$):

$$
w_{\text{pre}} = \frac{\hat{c}}{\hat{q}}, \quad
\hat{q}_{\text{new}} = \hat{q} - |q_{\text{tx}}|, \quad
\hat{c}_{\text{new}} = \hat{q}_{\text{new}} \cdot w_{\text{pre}}
$$

**Desdoblamiento** (vinculado a un evento de desdoblamiento): $\hat{q}$ cambia, $\hat{c}$ no.

!!! info "Orden"

    Dentro de la misma fecha: las adiciones se procesan antes que las reducciones. Así se asegura que una VENTA lea el PMC correcto, incluidas las COMPRAS del mismo día.
    El ingreso de efectivo de la fecha (dividendos, intereses) va antes que ambas, de modo que un ingreso reinvertido el mismo día —una
    reinversión automática del bróker— llega al fondo de rendimientos $R$ antes de la compra que lo gasta.

