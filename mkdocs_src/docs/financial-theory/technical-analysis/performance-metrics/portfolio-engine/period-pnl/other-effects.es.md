# 🧩 Otros efectos del período

Dos partes de Otros del período ([P&L período](index.md#decomposition)) pertenecen a un bróker, no a una posición. La vista de Período de la tabla de Posiciones las muestra en filas propias, entre los demás efectos del período, una por bróker.

<div class="screenshot-container" style="max-width: 900px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="Posiciones — efecto del tipo de cambio sobre el efectivo">
</div>

## 💵 Efecto del tipo de cambio sobre el efectivo {: #fx-on-cash }

Para cada bróker $b$ que mantiene efectivo en una moneda distinta de $C^*$, durante el período $(t_0, t_1]$, siendo $t_0$ el estado inicial:

$$
\mathrm{FXonCash}_b = \sum_{c \neq C^*} \Bigl[N_{b,c}(t_1)\,\mathrm{fx}(c, C^*, t_1) - N_{b,c}(t_0)\,\mathrm{fx}(c, C^*, t_0)\Bigr] - \sum_{\substack{m \in (t_0, t_1] \\ \mathrm{ccy}(m) \neq C^*}} s_m \cdot \mathrm{amount}_m \cdot \mathrm{fx}(\mathrm{ccy}(m), C^*, d_m)
$$

$N_{b,c}(t)$ es el saldo que $b$ mantiene en la moneda $c$ en $t$, escalado por la cuota del bróker, y $\mathrm{fx}$ el último tipo de cambio en esa fecha o anterior. La segunda suma recorre los movimientos de $b$ en una divisa extranjera con fecha en el período: cada importe, escalado por la cuota $s_m$, al tipo de cambio de su propia fecha $d_m$.

El primer término es el cambio de valor del efectivo extranjero, el segundo es lo que los movimientos aportaron o retiraron: la diferencia es lo que los tipos de cambio hicieron al efectivo que el bróker mantenía. Equivale a los resultados de cambio sobre el efectivo que el motor registra en los días de variación del tipo de cambio del período ([§6](../cash-pools.md#exchange-result-on-foreign-cash)). El efectivo en $C^*$ no tiene ninguno.

??? example "Ejemplo: dólares en un bróker con un panel en euros"

    Un bróker mantiene 1.000 USD durante todo el período mientras el tipo pasa de 0,90 a 0,92 EUR por USD:

    $$
    \mathrm{FXonCash} = 1{,}000 \times 0.92 - 1{,}000 \times 0.90 = +20 \text{ EUR}
    $$

    Con un depósito de 500 USD a mitad del período a 0,91, y 0,92 al final:

    $$
    \mathrm{FXonCash} = 1{,}500 \times 0.92 - 1{,}000 \times 0.90 - 500 \times 0.91 = 1{,}380 - 900 - 455 = +25 \text{ EUR}
    $$

    El depósito entró en el capital a 455 €; los +25 € son lo que los dólares ganaron frente al euro mientras el bróker los mantenía.

## 🔀 Transferencias a valor de mercado {: #transfers-at-market-value }

En una vista que selecciona solo algunos brókers, un tramo de transferencia cuyo otro lado está fuera de la vista es capital en especie a su valor de mercado en su fecha, mientras el coste de la posición se mueve con él ([Capital depositado](../deposited-capital/index.md)). Eso abarca los valores enviados a un bróker no seleccionado, recibidos de uno, o una transferencia sin contraparte.

Por tanto, la ganancia que las unidades acumularon en el otro bróker no está ni en $\Delta\mathrm{UGL}$ ni en Realizado: es la segunda parte de Otros. Para cada bróker $b$ de la vista, sobre los tramos $\ell$ con fecha en $(t_0, t_1]$:

$$
\mathrm{TMV}_b = \sum_{\ell \in (t_0, t_1]} \bigl(\mathrm{Cost}_\ell - \mathrm{Capital}_\ell\bigr)
$$

$\mathrm{Capital}_\ell$ es el valor de mercado que el tramo añade al capital (positivo cuando se recibe, negativo cuando se envía) y $\mathrm{Cost}_\ell$ el coste que mueve en la posición (mismo signo), ambos en $C^*$ con la cuota del bróker. Para unidades con valor de mercado $\mathrm{MV}$ y coste $C$:

| Tramo | $\mathrm{Capital}$ | $\mathrm{Cost}$ | Contribución |
|-----|---------|------|--------------|
| Enviado fuera de la vista | $-\mathrm{MV}$ | $-C$ | $+(\mathrm{MV} - C)$ |
| Recibido desde fuera de la vista | $+\mathrm{MV}$ | $+C$ | $-(\mathrm{MV} - C)$ |

La vista del emisor considera como resultado propio la ganancia que las unidades obtuvieron mientras las mantenía. La vista del receptor parte del valor con el que llegan, así que lo que ganaron antes no es su resultado y se excluye.

Una cifra por debajo del umbral de redondeo no se muestra, y el residual se reduce en el importe mostrado. Con ambos brókers seleccionados no cambia nada: el par es interno, y las unidades solo reparten el resultado entre las dos filas ([Contribución por posición](per-position.md)).

??? example "Ejemplo: unidades compradas en un bróker y enviadas a otro"

    10 unidades compradas a 50 cada una (coste 500 €) en el bróker A se envían al bróker B cuando valen 800 €.

    - **Vista solo de A:** las unidades salen con 800 € de capital y se llevan 500 € de coste: $\mathrm{TMV}_A = -500 + 800 = +300$ EUR.
    - **Vista solo de B:** las unidades llegan con 800 € de capital y 500 € de coste: $\mathrm{TMV}_B = 500 - 800 = -300$ EUR.
    - **Vista de A y B:** no hay tal fila.

