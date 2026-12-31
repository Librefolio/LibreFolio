# 📈 Rentabilidad anualizada neta

## 💡 Propósito

LibreFolio informa de la rentabilidad anualizada solo cuando la ventana observada es lo bastante larga como para que la capitalización compuesta sea significativa. La conversión compartida es:

$$
\boxed{r_{\mathrm{ann}} = (1+r_{\mathrm{cum}})^{365/d}-1}
$$

donde $d$ son días naturales. Es la inversa de:

$$
r_{\mathrm{cum}}=(1+r_{\mathrm{ann}})^{d/365}-1
$$

La implementación devuelve `None` cuando:

- $r_{\mathrm{cum}} \leq -1$
- $d < 30$
- el cálculo se desborda

!!! warning "Protección de treinta días"

    Una rentabilidad de una semana anualizada a 365 días puede dispararse a porcentajes sin sentido. Por tanto, LibreFolio suprime la anualización por debajo de 30 días y muestra un valor vacío en lugar de un CAGR matemáticamente correcto pero engañoso.

```mermaid
xychart-beta
    title "La misma ganancia del 1 %, anualizada"
    x-axis "Días en la ventana" [7, 14, 30, 90, 180, 365]
    y-axis "Rentabilidad anualizada (%)" 0 --> 70
    bar [68.0, 29.6, 12.9, 4.1, 2.0, 1.0]
```

Cuanto más corta es la ventana, más se multiplica una semana afortunada: un 1 % en 7 días equivale a un 68 % anual, $(1.01)^{365/7}-1$. Las dos barras a la izquierda de 30 días son los valores que LibreFolio nunca muestra.

## 🧾 Vista de posiciones

Para una posición abierta en «Tus posiciones» / resumen de cartera:

$$
r_{\mathrm{net}} =
\frac{
\mathrm{MarketComponent}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
}{
\mathrm{CostBasis}
}
$$

donde:

$$
\mathrm{MarketComponent} =
\begin{cases}
\mathrm{CurrentValue}-\mathrm{CostBasis}, & \text{existe valor de mercado}\\
0, & \text{sin precio / valorado al coste}
\end{cases}
$$

Ventana de anualización:

$$
d = t_{\mathrm{report}} - t_{\mathrm{first\ lot\ affecting}}
$$

Los tipos de transacción que afectan a lotes son:

$$
\{\text{BUY},\ \text{SELL},\ \text{ADJUSTMENT},\ \text{TRANSFER},\ \text{REWARD}\}
$$

Esto incluye sucesiones en especie, traspasos entre brókeres, recompensas recibidas en especie y posiciones creadas mediante ajustes. La antigua detección basada únicamente en BUY/SELL omitiría esas posiciones.

## 🪟 Vista por periodo {: #period-view }

Para la contribución por activo del periodo:

$$
\mathrm{PnL}_{period} =
\Delta \mathrm{UGL}
+ \mathrm{Realized}
+ \mathrm{Income}
- \mathrm{FeesTaxes}
$$

El porcentaje del periodo, cada una de sus partes y la rentabilidad anualizada se apoyan en **una sola base**: lo que valía la
posición al inicio, más todo lo que entró en ella durante el periodo.

$$
\mathrm{Base} = |\mathrm{StartValue}| + \sum_{e\,\in\,(t_{\mathrm{from}},\ t_{\mathrm{end}}]} E_e
\qquad
r_{\mathrm{period}} = \frac{\mathrm{PnL}_{period}}{\mathrm{Base}}
$$

| Qué entra | Contado a ($E_e$) |
|---|---|
| Una compra | su coste, en $C^*$, el mismo desde el que se mide el resultado |
| Una venta que abre o amplía un corto | lo que ingresa, como tamaño |
| Unidades de otro bróker del ámbito | su valor a la llegada; su coste histórico si habían salido antes del periodo |
| Unidades recibidas como recompensa | su valor al recibirlas, que también es un ingreso |
| Unidades recibidas de cualquier otro modo | el coste que llevan; nada en el caso de unidades gratuitas |

Una venta no resta nada a la base, y recomprar un corto no añade nada. Lo comprado hasta el final de $t_{\mathrm{from}}$ ya
está en $\mathrm{StartValue}$.

!!! example "Una compra a los diez días"

    La posición vale 100 al inicio. Diez días después compras 900 más, y al final ha perdido 200:

    $$
    r_{\mathrm{period}} = \frac{-200}{100 + 900} = -20\%
    $$

    Solo sobre el valor inicial se leería −200 %, una pérdida mayor que el dinero invertido.

Cuando se desconoce el coste de algo que entró, la base es desconocida y no hay porcentaje.

??? info "Lo que esta base no distingue"

    - **Cuándo llegó el dinero.** 900 comprados el segundo día y 900 comprados el último día pesan lo mismo.
    - **El mismo dinero usado dos veces.** Compras por 1.000, vendes a 1.100, vuelves a comprar a 1.100: la base es 2.100.
    - **Un corto puede perder más del 100 %**, porque su pérdida no tiene techo.

El mismo activo en varios brókeres ([Global](../../../../user/dashboard/positions/index.md#global-or-broker)) tiene la suma de
sus bases, pero un traspaso entre dos de ellos no es dinero nuevo y no cuenta nada.

### 📅 Ventana de anualización

$$
r_{\mathrm{ann}} =
\operatorname{annualize}\left(r_{\mathrm{period}},\ t_{\mathrm{last}}-t_{\mathrm{first}}\right)
$$

Para una posición mantenida al final, $t_{\mathrm{last}} = t_{\mathrm{end}}$ y la ventana empieza en el lote FIFO más antiguo que
siga abierto:

$$
t_{\mathrm{first}}=\max(t_{\mathrm{from}},\ t_{\mathrm{oldest\ open\ lot}})
$$

- **En cada bróker.** Un traspaso abre un lote con fecha de su llegada al bróker receptor. Un desdoblamiento de acciones
  reescala los lotes abiertos y conserva sus fechas.
- **Polvo.** Los lotes más antiguos que en conjunto contienen $10^{-5}$ unidades o menos, el residual que deja una venta, se
  apartan. Las cantidades son las de la participación del propietario en el bróker.

### 🔚 Posiciones cerradas en el periodo {: #closed-in-period }

Una posición está cerrada cuando su cantidad en $t_{\mathrm{end}}$, con la participación del propietario en el bróker, es igual o
inferior al umbral de polvo de $10^{-5}$ unidades. La base es la misma; la ventana es el tiempo que se mantuvo dentro del
periodo:

$$
t_{\mathrm{first}} = \max(t_{\mathrm{from}},\ t_{\mathrm{first\ opening}}), \qquad t_{\mathrm{last}} = \text{último día en que su cantidad cayó al umbral de polvo o por debajo}
$$

$t_{\mathrm{first\ opening}}$ es la primera adquisición de la posición en ese bróker, no la del último lote: los días a cero entre
dos cierres dentro del periodo permanecen en la ventana. Si se mantuvo menos de 30 días, no tiene rentabilidad anualizada (`—`).

Cuando salieron unidades de una forma que el resultado no cuenta, la ventana es el periodo completo: unidades trasladadas a un
bróker fuera del ámbito, aún en tránsito en $t_{\mathrm{end}}$, o salidas a un valor que nadie conoce; o un corto
recomprado con unidades recibidas de fuera del ámbito. Su ganancia falta en el
resultado, y una ventana más corta agrandaría lo que falta. Una posición abierta dentro del periodo no tiene entonces
rendimiento anualizado: el periodo completo contaría días en los que aún no existía.

??? example "Ejemplo: una posición vendida a los 90 días de un periodo de un año"

    En $t_{\mathrm{from}}$, la posición vale 1.100 con un coste de 1.000. Se vende toda 90 días después por 1.250:

    $$
    \mathrm{PnL}_{period} = (0 - 100) + (1{.}250 - 1{.}000) = +150
    \qquad
    r_{\mathrm{period}} = \frac{150}{1{.}100} = 13{,}64\%
    $$

    $$
    r_{\mathrm{ann}} = 1{,}1364^{365/90} - 1 \approx +68{,}0\%
    $$

    Los +100 no realizados con los que empezó salen de $\Delta\mathrm{UGL}$, el realizado añade +250.

??? example "Ejemplo: la mitad vendida, la mitad traspasada a otro bróker"

    En $t_{\mathrm{from}}$, la posición tiene 10 unidades, valoradas en 1.100 con un coste de 1.000. Cinco se venden por 625; cinco
    se traspasan a otro bróker del ámbito y valen 600 cuando llegan:

    $$
    \mathrm{PnL}_{period} = \underbrace{(0 - 100)}_{\Delta\mathrm{UGL}} + \underbrace{(625 - 500)}_{\text{Realizado}} + \underbrace{(600 - 500)}_{\text{tramo}} = +125
    \qquad
    r_{\mathrm{period}} = \frac{125}{1{.}100} = 11{,}36\%
    $$

    El bróker que recibió las cinco unidades y después las vendió por 660 las cuenta desde su valor a la llegada, en el resultado y
    en la base por igual: $(660 - 500) - (600 - 500) = +60$ sobre $600$, es decir, 10 %.

## 🧬 Lotes FIFO

La rentabilidad anualizada del lote FIFO es neta de los ingresos, comisiones e impuestos asignados:

$$
\mathrm{NetTotalPnL}_i =
\mathrm{MarketPnL}_i
+ \mathrm{RealizedPnL}_i
+ \mathrm{Income}_i
- \mathrm{Fees}_i
- \mathrm{Taxes}_i
$$

$$
\mathrm{NetTotalReturn}_i =
\frac{\mathrm{NetTotalPnL}_i}{\mathrm{OpeningValue}_i}
$$

El valor anualizado usa `net_total_return`, no el `total_return` bruto:

$$
r_{\mathrm{ann},i} =
\operatorname{annualize}
\left(
\mathrm{NetTotalReturn}_i,\ 
t_{\mathrm{lot\ end}}-t_{\mathrm{opening}}
\right)
$$

donde $t_{\mathrm{lot\ end}}$ es la fecha de cierre para lotes totalmente cerrados; en caso contrario, la fecha de fin del análisis.

## 🔗 Relacionados

- 🧭 [Resolución de precios](price-resolution.md) — fuente de las valoraciones de mercado y de las originadas por operaciones
- 📉 [ROI simple](roi.md) — contexto de rentabilidad principal y a nivel de posición
- 📊 [P&L período](period-pnl/index.md) — descomposición del periodo
- 🔬 [Análisis de lotes FIFO](../fifo-engine/fifo-lot-analysis/index.md) — métricas netas por lote
- ⚙️ [Motor de cartera](index.md) — modelo matemático completo
