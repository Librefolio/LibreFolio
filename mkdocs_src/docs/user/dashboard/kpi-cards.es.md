# 💰 Tarjetas KPI

Las tres tarjetas de la parte superior del panel responden a tres preguntas de un vistazo: **cuánto gané en este período**, **cómo de bien trabajó mi dinero** y **cuánto vale mi cartera**.

Siguen el rango temporal y el filtro de bróker de la parte superior de la página, y la página de un bróker muestra las mismas tarjetas solo para ese bróker. El icono **?** en la esquina de una tarjeta abre su sección más abajo.

<div class="screenshot-container" style="max-width: 700px; margin: 1.5rem auto 2rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="La parte superior del panel: los controles de período, divisa y bróker, y después las tres tarjetas KPI — P&L período con sus cuatro filas, Rentabilidades con el efecto timing y cuatro rentabilidades, Patrimonio neto con sus filas y barras">
</div>

- 📉 **[Tarjeta 1 — P&L período](#card-1-period-pl)** — el dinero que generaron tus inversiones en el período
- 📈 **[Tarjeta 2 — Rentabilidades](#card-2-returns)** — tus rentabilidades en porcentaje, y qué hizo tu timing con ellas
- 💰 **[Tarjeta 3 — Patrimonio neto](#card-3-net-worth)** — lo que posees, y tu ganancia desde el inicio

!!! note "Los brókeres compartidos se computan según tu participación"

    El panel suma los brókeres que **posees** con una participación superior al 0%, cada uno en proporción a esa participación: un propietario del 50% ve la mitad del valor y del P&L de ese bróker. Los brókeres en los que eres editor o lector no se cuentan aquí; su propia página los muestra, con sus importes completos. Consulta [Compartir brókeres](../brokers/sharing.md).

---

## 📉 Tarjeta 1 — P&L período {: #card-1-period-pl }

¿Cuánto dinero generaron tus inversiones en el período seleccionado? La tarjeta **P&L período** responde, dejando fuera el dinero que tú mismo moviste hacia dentro o hacia fuera.

<div class="kpi-card-crop-container card-period-pnl">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Tarjeta de P&L período">
</div>

**Métricas mostradas**

- **P&L período** — la cifra grande: $\text{NAV}_{\text{fin}} - \text{NAV}_{\text{inicio}} - \text{Flujos netos}$, siendo los flujos netos el capital que moviste hacia dentro o hacia fuera → [P&L período](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **La línea que hay debajo** — por ejemplo `-1,141 € (-1.95%)`: cuánto se movió tu P&L total desde ayer, y ese cambio como porcentaje del valor de la cartera de ayer (panel de abajo)
- **Variación no realizada** — cómo se movió la ganancia o pérdida no realizada de tus posiciones durante el período, incluido el efecto del tipo de cambio → [P&L período](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Ventas** — la ganancia o pérdida realizada de las ventas del período, frente al coste medio de las unidades vendidas → [Precio medio de compra (PMC)](../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md). Un ajuste que retira unidades cuenta como una venta por nada: una pérdida de lo que costaron esas unidades ([Ajustes salientes](../../financial-theory/instruments/transaction-types/adjustment.md#outgoing-adjustments))
- **Ingresos** — lo que te pagaron tus activos y tu efectivo: dividendos, intereses (cupones e intereses de P2P incluidos) y [Recompensas](../../financial-theory/instruments/transaction-types/reward.md) a su valor en el momento de recibirlos; su información emergente ofrece las tres cifras → [Dividendos e intereses](../../financial-theory/instruments/transaction-types/dividend-interest.md)
- **Comisiones e impuestos** — comisiones e impuestos registrados como transacciones; pasa el ratón por la fila para ver el desglose → [Comisión e impuesto](../../financial-theory/instruments/transaction-types/fee.md)

**Cómo leerlo**

- **Verde es ganancia, rojo es pérdida** — y un depósito o un retiro no es ninguna de las dos cosas.
- **Las cuatro filas explican la cifra grande.** Lo que no pueden ver está en la [vista Período](positions/period.md):
    - **Efecto del tipo de cambio sobre el efectivo** — lo que los tipos de cambio hicieron al efectivo que mantienes en otra divisa, una fila por cada bróker cuyo efectivo movieron los tipos de cambio;
    - **Traspasos a valor de mercado** — cuando miras solo algunos de tus brókeres, los valores trasladados desde o hacia un bróker fuera de tu selección cuentan a su valor de mercado del día, una fila por cada bróker implicado ([cómo funciona](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value));
    - **Residual de otros / conciliación** — el resto, como activos que se mueven entre dos de tus brókeres el primer o el último día.
- **La barra más larga** es la fila que más movió tu resultado.

??? info "📏 La línea bajo la cifra grande — cómo se calcula"

    Es el cambio de tu P&L total — tu ganancia o pérdida desde el inicio — de ayer a hoy, siendo *hoy* la fecha de fin del período. El porcentaje lo compara con el patrimonio neto de ayer — el valor de toda la cartera — tomado sin su signo:

    $$
    \Delta = \text{P}\&\text{L total}_{\text{hoy}} - \text{P}\&\text{L total}_{\text{ayer}} \qquad \text{porcentaje} = \frac{\Delta}{\left|\text{Patrimonio neto}_{\text{ayer}}\right|} \times 100
    $$

    - **El signo y el color siguen al cambio**, incluso cuando el P&L total es una pérdida: de `-558,10 €` a `-466,79 €` sobre un patrimonio neto de 10.000 €, la línea dice `+91,31 € (+0,91%)`.
    - **La base es la cartera, no el P&L total**: cerca de cero, un P&L total convertiría el mismo cambio en un porcentaje enorme que no dice nada.
    - **Solo falta cuando el período termina en el primer día de tu cartera**: no hay día anterior con el que comparar. El porcentaje se omite cuando el patrimonio neto de ayer es exactamente cero; un día sin cambios muestra `0,00%`.
    - **Un lunes** la línea abarca todo el fin de semana, ya que un día sin mercado mantiene los precios del último día de negociación.

### 💱 Variación no realizada por divisa {: #unrealized-change-by-currency }

Pasa el ratón por **Variación no realizada** para desglosarla por la divisa en la que están valorados tus activos — aquí con el euro como divisa de visualización:

| Fila | Qué muestra |
|-----|---------------|
| 📈 **Activos en USD** | Qué hicieron tus activos en dólares *en dólares* — su propia variación de precio — contabilizados al tipo de cambio del día |
| 💱 **Tipo USD → EUR** | Qué hizo el tipo de cambio con lo que pagaste por ellos |
| ❔ **USD, sin desglosar** | Solo cuando, en el primer o el último día, algunos de esos activos no tenían tipo de cambio o un coste de compra incompleto: su variación, sin desglosar |

Hay una fila 📈 por cada divisa, incluido el euro, y una fila 💱 por cada divisa distinta de tu divisa de visualización; en conjunto, las filas suman **exactamente** la variación no realizada.

Un activo sin ningún precio se valora por lo que te costó: ese día no tiene ninguna ganancia ni pérdida no realizada y no suma nada a ninguna fila.

??? example "Un ETF estadounidense en un panel en euros"

    Durante el período compraste 10 unidades por 400 €, cuando valían 500 USD. Al final del período valen 550 USD, y 1 USD = €0.75. La información emergente muestra:

    - 📈 **Activos en USD**: (550 − 500) × 0.75 = **+€37.50** — tu ETF ganó un 10% en dólares;
    - 💱 **Tipo USD → EUR**: 500 × 0.75 − 400 = **−€25.00** — el dólar perdió valor frente al euro;
    - en conjunto, la **variación no realizada**: 550 × 0.75 − 400 = **+€12.50**.

🔗 **Teoría**: [Variación no realizada por divisa](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/by-currency.md#unrealized-change-by-currency) — las fórmulas que hay detrás de cada fila

---

## 📈 Tarjeta 2 — Rentabilidades {: #card-2-returns }

¿Cómo de bien trabajó tu dinero, sea cual sea el tamaño de tu cartera? La tarjeta **Rentabilidades** responde en porcentajes, y su cifra grande te dice si tu timing ayudó.

<div class="kpi-card-crop-container card-returns">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Tarjeta de rentabilidades">
</div>

**Métricas mostradas**

- **Efecto timing** — la cifra grande, en puntos porcentuales (pp): $\text{MWRR}_{\text{acumulado}} - \text{TWRR}$ → [Efecto timing](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)
- **ROI** — la ganancia del período frente al capital invertido: lo que valía la cartera cuando empezó el período, más los depósitos y menos los retiros realizados desde entonces. Cuando el rango empieza antes de tu primera transacción, tu primer depósito también cuenta como capital, así que el ROI es el mismo que en todo tu historial → [ROI simple](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#dashboard-period-roi)
- **TWRR** — cómo se comportaron tus elecciones de activos, sea cual sea el momento de tus depósitos → [TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)
- **MWRR acumulado** y **MWRR anualizado** — tu rentabilidad personal, incluido el momento de los depósitos, durante el período y como tasa anual → [MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)

**Cómo leerlo**

- **Timing favorable** (verde): tendías a depositar antes de que subieran los precios. **Timing desfavorable** (rojo): tendías a depositar en los máximos. Cerca de cero se lee **Timing neutro**, ni verde ni rojo.
- **El TWRR juzga la estrategia, el MWRR tu resultado personal** — como para un gestor de fondos y un inversor.
- **Las cuatro filas cubren todo el período.**
- **`—` significa que no hay valor**: una rentabilidad que LibreFolio no puede calcular para el período.
    - **El MWRR** muestra `—` cuando tu cartera vale cero o menos al final del período, por ejemplo después de venderlo todo y retirar el efectivo ([MWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)). El TWRR se queda entonces en la rentabilidad que habías alcanzado ([Una cartera que has vaciado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#emptied)).
    - **El TWRR** muestra `—` cuando tus deudas superan lo que posees, o cuando el período no contiene ningún depósito ni retiro ([Cuándo no se muestra el TWRR](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).
    - **El efecto timing** necesita ambos: cuando falta uno, muestra un `—` gris, sin etiqueta de timing.
    - **El ROI nunca es `—`**: sin capital invertido en el período se lee `0,00%`.
- **Después de venderlo todo y retirar el efectivo**, el ROI es tu ganancia o tu pérdida sobre todo el dinero que aportaste, aquí y en la tarjeta Patrimonio neto ([Una cartera que has vaciado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/roi.md#emptied)).

---

## 💰 Tarjeta 3 — Patrimonio neto {: #card-3-net-worth }

¿Cuánto vale tu cartera al final del período, y cuánto ha ganado desde que empezaste? La tarjeta **Patrimonio neto** responde, efectivo incluido.

<div class="kpi-card-crop-container card-net-worth">
    <img class="gallery-img" data-category="dashboard" data-name="kpi-top" alt="Tarjeta de patrimonio neto">
</div>

**Métricas mostradas**

- **Patrimonio neto** — la cifra grande: valores a valor de mercado, más efectivo, más lo que esté en tránsito entre tus brókeres → [NAV / Patrimonio neto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **La línea que hay debajo** — por ejemplo `-1,141 € (-1.95%)`: tu P&L total desde el inicio, y entre paréntesis el ROI, es decir, el P&L total como porcentaje del capital que aportaste (panel de abajo)
- **Valor de mercado** — cuánto valen los activos que posees a precios de mercado → [NAV / Patrimonio neto](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)
- **Coste de compra** — lo que te costaron las posiciones que aún mantienes, cada compra al tipo de cambio de su propia fecha → [Valor contable](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md)
- **Efectivo** — el efectivo en tus brókeres; pasa el ratón para separar el capital que depositaste de las rentabilidades que obtuviste → [Grupos de efectivo](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/cash-pools.md#three-pool-cash-model)
- **Capital depositado (período)** — depósitos menos retiros en el período, en verde a la derecha y en rojo a la izquierda; pasa el ratón para ver los totales → [Capital depositado](../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)

$$
\text{P}\&\text{L total} = \text{Patrimonio neto} - \text{Capital aportado desde el inicio}
$$

Ese capital es cada depósito menos cada retiro, más el coste de compra de los valores que incorporaste sin efectivo, como una posición de apertura; el ROI entre paréntesis divide el P&L total entre él.

**Cómo leerlo**

- **¿Fecha de fin o período?** La cifra grande y las tres primeras filas son valores en la fecha de fin; el Capital depositado (período) cuenta solo los movimientos entre el inicio y el fin.
- **La pequeña marca (caret) sobre una barra marca su valor al inicio del período (pasa el ratón por encima); el Valor de mercado se vuelve rojo cuando termina por debajo de ese valor.**
- **El Patrimonio neto incluye el efectivo**, a diferencia del "valor de los títulos" de un extracto bancario.
- **El P&L total no es un cambio diario**: para el pulso de hoy, consulta la pequeña línea de la Tarjeta 1.

---

## 🔗 Relacionado

- 🔍 **[Posiciones y análisis](positions/index.md)** — los mismos resultados, posición por posición
- 📊 **[Gráficos](charts/index.md)** — la vista **P&L** del gráfico de Crecimiento sigue tu P&L total a lo largo del tiempo
- 📐 **[Resumen de métricas de rendimiento](../../financial-theory/technical-analysis/performance-metrics/index.md)** — cada métrica de estas tarjetas, con su fórmula
- 🛠️ **[Detalles técnicos](../../developer/frontend/pages/index.md#dashboard)** — para desarrolladores: de dónde salen las cifras de las tarjetas

---

*[⬅️ Volver al resumen del panel](index.md)*
