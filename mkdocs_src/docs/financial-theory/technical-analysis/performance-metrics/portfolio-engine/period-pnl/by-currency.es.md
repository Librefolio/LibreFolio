# 💱 Variación no realizada por moneda {: #unrealized-change-by-currency }

$\Delta\mathrm{UGL}$ se desglosa por la moneda $A$ en la que se valoran los activos. Para las posiciones en la moneda $A$ en el día $t$, sea

| Símbolo | Significado |
|--------|---------|
| $\mathrm{MV}_A(t)$ | Su valor de mercado en $C^*$, al precio y tipo de cambio del día |
| $\mathrm{Cost}^{A}_A(t)$ | Su coste histórico en $A$ |
| $\mathrm{Cost}^{*}_A(t)$ | Su coste histórico en $C^*$ |
| $r_A(t) = \mathrm{fx}(A, C^*, t)$ | El tipo de cambio del día |

El coste de cada adquisición en $A$ procede de su coste en $C^*$ en la fecha de adquisición, $c^{A} = c^{*} \cdot \mathrm{fx}(C^*, A, d)$ (o del importe pagado, cuando se pagó en $A$). La ganancia/pérdida no realizada se desglosa entonces exactamente en un **efecto del activo** y un **efecto del tipo de cambio**:

$$
E^{\text{asset}}_A(t) = \mathrm{MV}_A(t) - \mathrm{Cost}^{A}_A(t)\, r_A(t)
$$

$$
E^{\text{fx}}_A(t) = \mathrm{Cost}^{A}_A(t)\, r_A(t) - \mathrm{Cost}^{*}_A(t)
$$

$$
E^{\text{asset}}_A(t) + E^{\text{fx}}_A(t) = \mathrm{MV}_A(t) - \mathrm{Cost}^{*}_A(t) = \mathrm{UGL}_A(t)
$$

Para una cotización expresada en $A$, $\mathrm{MV}_A(t) = \frac{q}{qbq} \cdot \mathrm{mark}_A(t) \cdot r_A(t)$, por lo que el efecto del activo es el cambio propio de los activos en su moneda, convertido al tipo de cambio del día:

$$
E^{\text{asset}}_A(t) = \Bigl(\frac{q}{qbq} \cdot \mathrm{mark}_A(t) - \mathrm{Cost}^{A}_A(t)\Bigr)\, r_A(t)
$$

El efecto del tipo de cambio es cero el día de cada compra. Para $A = C^*$, $r = 1$ y $\mathrm{Cost}^{A} = \mathrm{Cost}^{*}$: el efecto del tipo de cambio se anula, y los activos que ya están en la moneda del informe solo tienen efecto del activo.

Una posición en una moneda $A \neq C^*$ que no se puede desglosar en el día $t$ —sin valor de mercado, sin tipo $r_A(t)$, o con un coste incompleto en cualquiera de las dos monedas— suma en su lugar todo su $\mathrm{MV} - \mathrm{Cost}^{*}$ (con $\mathrm{MV} = 0$ cuando no tiene valor de mercado) a una parte **sin desglosar** $E^{\text{unsplit}}_A(t)$. Las posiciones en $C^*$ siempre cuentan en el efecto del activo.

Una posición valorada a su coste porque su activo no tiene ninguna cotización ([Motor de cartera — §3](../position-state.md#3-position-state)) tiene $\mathrm{MV} = \mathrm{Cost}^{*}$ y no suma a ninguna parte: desglosarla inventaría un efecto del activo y un efecto del tipo de cambio de signo opuesto.

Las filas del período son los cambios entre los dos estados límite del período —el último estado en $t_0$ o antes (cero si no hay ninguno) y el estado en $t_1$—, los mismos dos estados que $\Delta\mathrm{UGL}$:

$$
\Delta E^{k}_A = E^{k}_A(t_1) - E^{k}_A(t_0), \qquad k \in \{\text{asset}, \text{fx}, \text{unsplit}\}
$$

$$
\sum_{A}\ \sum_{k} \Delta E^{k}_A = \Delta\mathrm{UGL} \quad \text{exactamente}
$$

??? example "Ejemplo: un ETF estadounidense con un panel en euros"

    10 unidades compradas por 400 € cuando valían 500 USD, de modo que $\mathrm{Cost}^{*} = 400$ EUR y $\mathrm{Cost}^{A} = 500$ USD.

    | Día | Valor en USD | $r_{USD}$ | MV en EUR | $E^{\text{asset}}$ | $E^{\text{fx}}$ | $\mathrm{UGL}$ |
    |-----|-------|-----------|---------------|--------------------|-----------------|----------------|
    | $t_0$ | 520 USD | 0.78 | 405.60 | $(520-500) \times 0.78 = 15.60$ | $500 \times 0.78 - 400 = -10.00$ | 5.60 |
    | $t_1$ | 550 USD | 0.75 | 412.50 | $(550-500) \times 0.75 = 37.50$ | $500 \times 0.75 - 400 = -25.00$ | 12.50 |

    $$
    \Delta E^{\text{asset}} = +21.90, \qquad \Delta E^{\text{fx}} = -15.00, \qquad \Delta\mathrm{UGL} = +6.90 \text{ EUR}
    $$

    El ETF ganó en dólares (+21,90 €), el dólar perdió terreno frente al euro (−15,00 €): juntos, los +6,90 € de la variación no realizada del período.

