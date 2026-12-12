# 📉 ¿Cuánto dañó cada uno de estos? {: #how-much-did-each-hurt }

Esta sección pone todos los activos en la misma escala de daño: sus peores pérdidas en el periodo y cuánto sigue por debajo de su máximo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="La tabla ¿Cuánto dañó cada uno de estos?: una fila por activo con Mal día, Mal mes, Peor caída y cuánto duró, Por debajo del máximo ahora y Subida hasta el máximo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Mal día** — la pérdida media en el 5 % de los días peores (CVaR al 95 %) → [VaR condicional](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Mal mes** — lo mismo en tramos reales de un mes → [VaR condicional](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Peor caída** — la caída más profunda desde un máximo; *duró N d* cuenta los días hasta que el activo volvió a ese nivel, o hasta el final del periodo → [Caída máxima](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Por debajo del máximo ahora** — cuánto está por debajo de su nivel más alto en el periodo → [Caída actual](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Subida hasta el máximo** — la ganancia necesaria para volver a ese nivel: estar un 20 % por debajo exige un +25 % → [Lo que hace falta para recuperarse](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**Cómo leerla**

- **Cada columna es su propio horizonte**, desde un día hasta todo el periodo: compara los activos en una columna, nunca sumes las columnas.
- **No es una clasificación**: la tabla se abre en el orden de tu selección. Haz clic en el título de una columna para ordenar la tabla, o pasa el cursor por él (en un teléfono, mantén pulsado) para ver qué mide.
- **En un periodo corto**, **Mal día** y **Mal mes** pueden quedar vacíos mientras las columnas de caída están completas: necesitan más historial.

---

*[⬅️ Volver a la pestaña Correlación](index.md)*
