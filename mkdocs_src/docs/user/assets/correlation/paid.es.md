# ⚖️ ¿Qué pagó cada uno de estos por su riesgo? {: #what-did-each-pay }

Esta sección contrapone riesgo y recompensa —cuánto osciló cada activo y qué rentabilidad dio de media al año— en una tabla y un gráfico. Con un índice de referencia elegido en *Comparado con*, también muestra cómo se movió cada activo con él.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="¿Qué pagó cada uno de estos por su riesgo? con el S&P 500 como índice de referencia: su fila coloreada que abre la tabla, la línea del periodo y el gráfico con los círculos de los activos, el rombo del índice de referencia y la línea discontinua" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Volatilidad** — cuánto oscilaron las rentabilidades, en términos anuales → [Volatilidad](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rent. anual** — la *rentabilidad media anual*: la rentabilidad media del periodo, escalada a un año → [Anualización observada](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — la rentabilidad obtenida por unidad de oscilación a la baja → [Ratio de Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — la rentabilidad obtenida por unidad de volatilidad → [Ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — con un índice de referencia: cuánto se movió el activo cuando lo hizo el índice de referencia → [Beta y rendimiento activo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Correlación** — con un índice de referencia: con qué fuerza se movieron juntos los dos → [Selección del índice de referencia](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Diferencia**, **Tracking error** y **Ratio de información** — con un índice de referencia: cuánto terminó cada activo por encima o por debajo de él en el periodo, en puntos porcentuales; cuánto se alejaron los dos, en un año; y cuán regular fue esa brecha → [Beta y rendimiento activo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Línea riesgo/rentabilidad** — con un índice de referencia: la línea discontinua trazada a través de él en el gráfico → [La línea riesgo/rentabilidad](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Cómo leerla**

- **No es una clasificación**: la tabla se abre con la fila del índice de referencia y luego tu selección en su propio orden. Haz clic en el título de una columna para ordenar la tabla.
- **La línea bajo la tabla** indica el periodo exacto que hay detrás de las cifras y avisa cuando es más corto que el tuyo —normalmente por un activo con menos historial.
- **En el gráfico**, más a la derecha significa más oscilación y más arriba, mayor rentabilidad media; el índice de referencia es el rombo. Un círculo por encima de la línea discontinua estuvo mejor remunerado por su riesgo que el índice de referencia. Haz clic en una fila o en un círculo para resaltar ese activo tanto en la tabla como en el gráfico.

!!! warning "La rentabilidad media anual no es la rentabilidad que viviste"

    En un activo muy volátil, la rentabilidad que realmente se vivió es menor: no interpretes la altura de un punto como lo que ganó el activo. Además, procede solo de los precios: los cupones y dividendos aún no están incluidos.

## 🎯 Elegir el índice de referencia {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="El selector Comparado con abierto: búsqueda, filtros de Tipo y Divisa, los activos utilizables y, después, en solo lectura, los no utilizables en este periodo, cada uno con su motivo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Un índice de referencia para todas las páginas de riesgo**: tu elección en *Comparado con* también se aplica a las páginas de riesgo del panel, de los brókers y de los activos, para que sigan siendo comparables.
- **Su fila abre la tabla**, con un guion en **Beta** y **Correlación**: el índice de referencia no se compara consigo mismo. También puede ser uno de tus activos seleccionados.
- **Los activos que no se pueden medir en el periodo** aparecen aparte en el selector, en solo lectura. Un índice de referencia entre ellos sigue elegido, pero no se usa hasta que elijas un periodo que le venga bien.

---

*[⬅️ Volver a la pestaña Correlación](index.md)*
