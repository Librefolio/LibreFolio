# 📈 Período — cuánto ganó cada posición {: #performance }

¿Qué posiciones ganaron o perdieron dinero en el período, y cómo? **Período** enumera cada posición del período,
abierta o cerrada desde entonces, empezando por las que más se movieron. LibreFolio lo calcula la primera vez que lo
abres, así que puede tardar un momento.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="La pestaña Posiciones en Período, vista de tabla: una fila por cada posición del período con su P&L período desglosado en variación no realizada, ventas, ingresos y comisiones" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Columnas

- **P&L período**, desglosado como en la [tarjeta de P&L período](../kpi-cards.md#card-1-period-pl) en
  **Variación no realizada**, **Ventas**, **Ingresos** y **Costes** →
  [P&L período](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Anualizado**: el resultado del período como tasa anual, sobre el tiempo que la posición se mantuvo en el período →
  [Rentabilidad anualizada neta](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** para las posiciones abiertas y, ocultos al principio, **Valor inicial**, **Valor final**,
  **Lote abierto más antiguo** y **Estado**

!!! example "Una posición mantenida todo el período"

    Una posición que valía 1.000 € al inicio vale 1.080 € al final y pagó 20 € en dividendos. Su P&L período
    es +100 €: **Variación no realizada** +80 €, **Ingresos** +20 €.

## 👁️ Cómo leerlo {: #how-to-read-it }

- Las **posiciones cerradas** aparecen en cursiva o llevan una insignia **Cerrada** en el gráfico. Para listar solo
  un tipo, muestra **Estado** y fíltralo.
- El **P&L período de una posición** puede diferir de su ganancia total: solo cuenta el período.
- El **Valor inicial** y el **Valor final** se calculan igual que el **Valor** en **Cartera**, de modo que las filas,
  junto con los **Otros efectos del período**, cuadran con la [tarjeta de P&L período](../kpi-cards.md#card-1-period-pl).
- **Un `—` en Variación no realizada** significa que no se pudo calcular un valor, como un tipo de cambio ausente o
  un coste de compra ausente: no es un cero.
- Los **títulos traspasados entre dos de tus brókers** reparten su resultado: el bróker de origen se queda con lo que
  hicieron hasta que llegaron, y el de destino con lo que hicieron después. El total no cambia.
- **Los porcentajes**, en el mapa y en **Anualizado**, se calculan sobre el valor inicial más todo lo que entró en la posición
  durante el período. Una venta no resta nada, y una compra cuenta igual el primer día que el último.
- **En el mapa**, las ganancias se apilan a la derecha del cero y las pérdidas a la izquierda, y el resultado neto
  cierra la fila.

??? info "`—` en Anualizado"

    Una posición cerrada en el período tras menos de 30 días de tenencia en él muestra `—`: es demasiado poco tiempo
    para que una tasa anual signifique algo.

---

## 🧩 Otros efectos del período

Lo que no pertenece a ninguna posición tiene sus propias filas:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="La tabla de Otros efectos del período bajo la lista del período: efecto del tipo de cambio sobre el efectivo de dos brókeres, cada uno con su categoría y su P&L período" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Fila | Qué contiene |
|---|---|
| **Ingreso no asignado** / **Costes no asignados** | Ingresos y costes registrados sin un activo |
| **Efecto del tipo de cambio sobre el efectivo** | Lo que los tipos de cambio hicieron al efectivo que tienes en otra divisa, una fila por cada bróker cuyo efectivo movieron |
| **Transferencias a valor de mercado** | Cuando solo miras algunos brókers: la ganancia de los títulos movidos hacia o desde un bróker fuera de tu selección, generada antes de que cruzaran ([Transferencias a valor de mercado](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)) |
| **Otro / residuo de conciliación** | Lo que queda (abajo) |

??? info "Qué entra en el residuo de conciliación"

    - Una divisa cambiada con un coste.
    - La variación del tipo de cambio del efectivo en tránsito entre dos de tus brókers.
    - Títulos en tránsito entre ellos el primer o último día del período.
    - Una venta excluida de **Ventas** porque falta un tipo de cambio o un coste de compra.
    - El coste de compra de un resto mínimo, de 0,00001 unidades o menos, que puede dejar una venta de casi todas las unidades.

    → [Efecto del tipo de cambio sobre el efectivo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#fx-on-cash)

??? tip "🙈 Ocultar importes — qué sigue mostrando el gráfico"

    Con **Ocultar importes** activado (el botón del ojo en la barra superior), los importes y el eje del gráfico se
    convierten en `•••`, como en `+€•••`. Los signos, las divisas, los porcentajes, la longitud de las barras y los
    colores se mantienen, así que sigues viendo quién ganó o perdió. Consulta
    [Modo privacidad](../../settings/preferences.md#privacy-mode).

---

## 🔗 Relacionado

- 📋 **[Posiciones](holdings.md)** — lo que posees en la fecha final
- 💰 **[Tarjetas KPI](../kpi-cards.md)** — el P&L período de toda la cartera
