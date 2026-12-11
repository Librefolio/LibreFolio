# 📈 Periodo — lo que ha ganado cada posición {: #performance }

¿Qué posiciones ganaron o perdieron dinero en el periodo, y cómo? **Periodo** lista todas las posiciones del periodo, abiertas o cerradas desde entonces, empezando por las que más se movieron. LibreFolio lo calcula la primera vez que lo abres, así que puede tardar un momento.

**Métricas mostradas**

- **P&L período**, desglosado como en la [tarjeta de P&L período](../kpi-cards.md#card-1-period-pl) en **Variación no realizada**, **Ventas**, **Ingresos** y **Costes** → [P&L período](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Anualizada** — el resultado del periodo como tasa anual, durante el tiempo que la posición se mantuvo en el periodo; `—` para una posición cerrada en el periodo tras menos de 30 días de tenencia en él, un plazo demasiado corto para que una tasa anual signifique algo → [Rentabilidad anualizada neta](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** para posiciones abiertas y, ocultas por defecto, **Valor inicial**, **Valor final**, **Lote abierto más antiguo** y **Estado**
- **Otros efectos del periodo** — lo que no pertenece a ninguna posición: **Ingresos no asignados** y **Costes no asignados**, registrados sin un activo; **Efecto del tipo de cambio sobre el efectivo**, lo que hicieron los tipos de cambio en el periodo con el efectivo que tienes en otra moneda, con una fila solo para un bróker cuyo efectivo se movió; **Transferencias a valor de mercado**, cuando solo miras algunos de tus brókeres, la ganancia que generaron los valores transferidos hacia o desde un bróker fuera de tu selección antes de cruzar el límite, una fila por bróker ([Transferencias a valor de mercado](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)); y el **Residuo de otros / conciliación**, lo que queda —una divisa cambiada con un coste, el movimiento del tipo de cambio del efectivo en su camino entre dos de tus brókeres, valores en su camino entre ellos el primer o último día del periodo, una venta excluida de **Ventas** porque falta un tipo de cambio o un coste de compra, o el coste de compra de un pequeño resto —0.00001 unidades o menos, que puede dejar una venta de casi todas las unidades y que no cuenta como posición— → [Efecto del tipo de cambio sobre el efectivo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#fx-on-cash)

**Cómo leerlo**

- **Las posiciones cerradas** están en cursiva o llevan una insignia **Cerrada** en el gráfico; para listar solo un tipo, muestra **Estado** y fíltralo.
- **En el Mapa**, las ganancias se apilan a la derecha del cero y las pérdidas a la izquierda, y el resultado neto cierra la fila; cada porcentaje se compara con el valor inicial de la posición.
- **El P&L período de una posición** puede diferir de su ganancia acumulada: solo cuenta el periodo.
- **El valor inicial** y **el valor final** se calculan como el **Valor** en **Cartera** —mismos precios, un activo sin precio a lo que te costó, el tipo de cambio de cada día—, de modo que las filas más los **Otros efectos del periodo** cuadran con la [tarjeta de P&L período](../kpi-cards.md#card-1-period-pl). Un **`—`** en **Variación no realizada** significa que no se pudo calcular un valor, como un tipo de cambio o un coste de compra faltante: no es un cero.
- **Los valores movidos entre dos de tus brókeres** durante el periodo reparten su resultado: la fila del bróker emisor conserva lo que hicieron hasta que llegaron y la del bróker receptor, lo que hicieron después; el total no cambia.

??? tip "🙈 Ocultar importes — lo que el gráfico sigue mostrando"

    Con **Ocultar importes** activado (el botón del ojo en la barra superior), los importes y el eje del gráfico se convierten en `•••`, como en `+€•••`. Los signos, las monedas, los porcentajes, las longitudes de las barras y los colores se mantienen, así que sigues viendo quién ganó o perdió y cuánto en comparación con los demás. Consulta [Modo privacidad](../../settings/preferences.md#privacy-mode).
