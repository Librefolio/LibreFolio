# 📐 Una reproducción diaria {: #9-one-daily-replay }

*§9 del modelo del [Motor de cartera](index.md).*

| Rango | Intervalo de fechas | Función |
|-------|-----------|------|
| Reproducción | $[\min(t_{\mathrm{first}},\ t_0),\ t_1]$ | Todos los días, con las mismas reglas: efectivo, cantidad, PMC, fondos, precios, FX, estados de posición y de cartera |
| Marco | $[t_0,\ t_1]$ | Los días cuyos estados se devuelven |

Hay una sola reproducción, desde el primer movimiento $t_{\mathrm{first}}$ (o $t_0$, cuando es anterior) hasta $t_1$. Los estados se devuelven desde $t_0$, así que el estado de un día no depende del marco en el que se lee.

Un movimiento con fecha anterior a $t_0$ sigue las mismas reglas que cualquier otro. Se convierte al tipo de cambio de su propia fecha y mueve los fondos del PMC y los fondos de efectivo K/R/W; en cada día en que cambia el tipo de cambio de una moneda extranjera mantenida se revalúa el efectivo y el resultado de cambio entra en los fondos ([§6](cash-pools.md#6-three-pool-cash-model-per-broker-k_b-r_b-w)).

```mermaid
flowchart LR
    D["Día siguiente"] --> Q{"¿Algo nuevo?"}
    Q -->|"no"| C["Arrastrar el estado anterior"]
    Q -->|"movimiento, tipo de cambio, cotización, desdoblamiento,<br>límite de tránsito, precio o tipo de cambio que se vuelve obsoleto"| N["Calcular un nuevo estado"]
```

Un día en el que no cambia ningún término del modelo arrastra el estado del día anterior. El primer día reproducido y el inicio del marco siempre se calculan.

**Cuándo un precio se vuelve obsoleto.** Un precio arrastrado es obsoleto una vez que su última observación $o$ (una cotización o una operación de COMPRA/VENTA) tiene más de $\theta = 7$ días de antigüedad. El indicador se calcula para cada día, pero el motor inicia un nuevo estado el primer día obsoleto, $o+\theta+1$, solo cuando el precio aún se arrastra entonces:

$$
\text{punto de obsolescencia en } o+\theta+1 \iff \text{ninguna observación del activo cae en } (o,\ o+\theta+1]
$$

Una observación más nueva dentro de ese tramo es un cambio propio y renueva la antigüedad del precio: con una cotización del viernes seguida de una cotización del lunes, viernes + 8 días no es un punto de obsolescencia, porque el precio en uso entonces es el del lunes y no es obsoleto.

**Cuándo un tipo de cambio se vuelve obsoleto.** Un tipo de cambio leído para valorar los valores mantenidos (la moneda del activo y de sus cotizaciones frente a $C^*$) se vuelve obsoleto de la misma manera: cuando la fila almacenada de la que procede, con fecha $r$, tiene más de $\theta$ días de antigüedad, el día $r+\theta+1$ inicia un nuevo estado, a menos que una fila más nueva lo reemplace antes.

El estado entonces lleva el par `CCY/C*` con la fecha $r$ de su fila, y el informe lo lista en `data_quality.stale_fx_pairs` como `{pair, last_rate_date, stale_days}` para el día de valoración. El tipo de cambio sigue siendo el último conocido: la obsolescencia es un indicador, no un valor distinto.

## 🪜 Estados diarios como tramos {: #daily-states-as-steps }

Entre dos días que cambian el estado, cada valor del informe es idéntico. Por tanto, el informe de cartera devuelve **un punto por tramo sin novedades**, no uno por día natural: cada punto vale desde su `date` hasta su `through`, ambos incluidos.

La respuesta lleva `range {start, end}`, la ventana después del recorte a los días que tienen estado.

```json
{
  "range": {"start": "2026-10-23", "end": "2026-10-26"},
  "history": [
    {"date": "2026-10-23", "through": "2026-10-25", "nav_value": {"code": "EUR", "amount": "10450.00"}, "twrr": "0", "roi": "0.045000"},
    {"date": "2026-10-26", "through": "2026-10-26", "nav_value": {"code": "EUR", "amount": "10462.50"}, "twrr": "0.001196", "roi": "0.046250"}
  ],
  "mwrr_line": [
    {"date": "2026-10-23", "annualized": "0", "cumulative": "0"},
    {"date": "2026-10-25", "annualized": "0", "cumulative": "0"},
    {"date": "2026-10-26", "annualized": "0.156557", "cumulative": "0.001196"}
  ]
}
```

Un fondo mantenido el viernes 23, el sábado 24, el domingo 25 y el lunes 26 de octubre, cotizado el viernes y el lunes (las cifras son ilustrativas y se omiten los demás campos de un punto). El NAV del sábado es el NAV del tramo que lo contiene: $\mathrm{NAV}(t)$ se lee del punto con `date` $\le t \le$ `through`, mediante una búsqueda por fecha y sin cálculo.

- **Qué series.** `history`, `allocation_history.*`, `broker_pnl_history[].points` y `pnl_candles.points`. Las series de eventos (ingresos, costes, depósitos, financiación de adquisiciones) no cambian: un punto por evento.
- **Tramos maximales.** Dos tramos adyacentes nunca llevan valores idénticos; los tramos de un bróker son maximales para su propio P&L, no para el de la cartera.
- **Huecos.** Un día que ningún tramo cubre no tiene valor: un bróker que empieza a mitad de ventana, o un día sin una vela de P&L (un activo mantenido no se pudo valorar).
- **TWRR y ROI** permanecen dentro de los tramos. En un día tranquilo, el factor TWRR es exactamente 1 y el ROI no cambia. El primer punto del TWRR es 0, al ser relativo al periodo, salvo que el periodo se abra en un [día que parte de cero](twrr.md#zero-start-day): entonces es la rentabilidad de ese día. Y el capital del ROI es el de la tarjeta ([El ROI de un periodo](roi.md#dashboard-period-roi)).
- **Sin TWRR en un tramo con un NAV por debajo de 0, o tras una pérdida total.** Un tramo así lleva `null`, bajo la misma regla que la tarjeta ([Cuándo no se muestra el TWRR](twrr.md#when-no-twrr)). La cadena sigue capitalizando a través de él, de modo que el TWRR vuelve en cuanto el NAV está de nuevo por encima de cero. Una cartera que has vaciado conserva, con NAV 0, [el TWRR que había alcanzado](twrr.md#emptied).
- **MWRR** se mueve cada día, porque el tiempo pasa, y con varios flujos no tiene forma cerrada. No está en los tramos sino en `mwrr_line`, una serie de **valores reales**, cada uno igual al [MWRR](mwrr.md) del periodo que termina ese día, bajo la misma regla que la tarjeta (sin tasa cuando el valor de la cartera o el capital neto invertido no son positivos).
- **Puntos de `mwrr_line`.** Uno en el `date` y otro en el `through` de cada tramo, el primero fijado a 0. Dentro de un tramo de más de 62 días añade el último día de cada mes natural estrictamente dentro de él, como máximo 24 por tramo, distribuidos uniformemente.
- **Calidad de datos** sigue la misma idea: `incomplete_nav_ranges`, `incomplete_book_value_ranges`, `incomplete_allocation_ranges` e `incomplete_valuation_ranges` son listas de `{start, end}` con los días consecutivos combinados. `missing_fx_pairs[].dates` contiene solo las fechas de los movimientos, y `missing_fx_pairs[].ranges` los días de valoración, combinados.
