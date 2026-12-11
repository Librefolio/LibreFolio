# ⏱️ Efecto timing

## 💡 ¿Qué es?

El **efecto timing** mide cuánto han afectado el momento y el tamaño de tus depósitos y retiros (flujos de efectivo) a tu rentabilidad personal como inversor en comparación con la rentabilidad de la estrategia subyacente, neutralizando el efecto de los flujos de efectivo externos.

Se calcula como la diferencia entre tu rentabilidad acumulada ponderada por dinero y tu rentabilidad acumulada ponderada por tiempo:

$$
\text{Efecto timing} = \text{MWRR}_{\text{cumulative}} - \text{TWRR}_{\text{cumulative}}
$$

Se expresa en **puntos porcentuales (pp)**.

---

## 🧮 Cómo interpretar el efecto timing

Al comparar la [MWRR acumulada](mwrr.md#cumulative-mwrr) (que incluye el momento de los flujos de efectivo) con la [TWRR acumulada](twrr.md) (que neutraliza el momento de los flujos de efectivo), el efecto timing resalta la diferencia entre la rentabilidad personal del inversor y la rentabilidad de la estrategia, atribuible al momento y al tamaño de los flujos de efectivo:

- **efecto timing positivo ($> 0$ pp):** Tus flujos de efectivo se produjeron en momentos favorables (p. ej., comprando activos con descuento durante una caída del mercado). Tu rentabilidad personal (MWRR) es mayor que la rentabilidad pura de la estrategia (TWRR).
- **efecto timing negativo ($< 0$ pp):** Tus flujos de efectivo se produjeron en momentos desfavorables (p. ej., depositando grandes sumas en el máximo del mercado justo antes de una corrección). Tu rentabilidad personal (MWRR) es menor que la rentabilidad pura de la estrategia (TWRR).
- **efecto timing cercano a cero ($\approx 0$ pp):** Tus flujos de efectivo tuvieron poco o ningún impacto en el rendimiento (p. ej., si realizaste depósitos muy pequeños o si el mercado se mantuvo plano durante tus transacciones).

Ambos enfoques utilizan el mismo flujo de NAV del motor de cartera y el mismo modelo de flujos con línea base de capital. Por lo tanto, los ajustes de capital en especie afectan de forma coherente tanto a los límites de la MWRR como a los de la TWRR.

---

## 🔢 Ejemplos numéricos

### 📈 Ejemplo 1: efecto timing positivo (entradas favorables)
* **TWRR acumulada (rentabilidad de la estrategia):** $+20\%$
* **MWRR acumulada (rentabilidad del inversor):** $+28\%$

$$
\text{Efecto timing} = 28\% - 20\% = +8\text{ pp}
$$

* **Interpretación:** La estrategia de los activos subyacentes generó una rentabilidad de $+20\%$. Sin embargo, como añadiste una cantidad significativa de capital a la cartera antes de que el mercado subiera con fuerza, tu rentabilidad personal ponderada por dinero aumentó hasta $+28\%$. El momento y el tamaño de tus entradas aportaron **$+8$ puntos porcentuales** de rentabilidad adicional.

### 📉 Ejemplo 2: efecto timing negativo (entradas desfavorables)
* **TWRR acumulada (rentabilidad de la estrategia):** $+20\%$
* **MWRR acumulada (rentabilidad del inversor):** $+12\%$

$$
\text{Efecto timing} = 12\% - 20\% = -8\text{ pp}
$$

* **Interpretación:** La estrategia de los activos subyacentes generó una rentabilidad de $+20\%$. Sin embargo, añadiste una cantidad significativa de capital cerca del máximo del mercado justo antes de una caída. Esto concentró una mayor parte de tu dinero durante un período de bajo rendimiento, arrastrando tu rentabilidad personal ponderada por dinero hasta $+12\%$. El momento de tus flujos tuvo un efecto de **$-8$ puntos porcentuales** sobre tu rentabilidad.

---

## ⚖️ Qué capta y qué no

### 🎯 Qué capta
- **Impacto del momento de los depósitos/retiros:** si añadiste efectivo durante los mínimos del mercado (comprando barato) o los máximos (comprando caro).
- **Impacto del tamaño de los flujos:** los flujos de efectivo más grandes tienen una ponderación más fuerte y un mayor impacto en la MWRR, lo que el efecto timing refleja.
- **La «brecha del inversor»:** la distancia entre la rentabilidad de la estrategia y la rentabilidad realmente obtenida por el inversor, debido al momento y al tamaño de los flujos de efectivo.

### 🚫 Qué no capta
- **Beneficio monetario absoluto:** puede existir un efecto timing positivo de $+5$ pp incluso si la cartera tiene una pérdida neta (p. ej., la TWRR es $-20\%$ y la MWRR es $-15\%$). Usa el [P&L período](period-pnl/index.md) para evaluar las ganancias monetarias.
- **Riesgo y volatilidad:** no indica el perfil de riesgo ni la volatilidad de los activos.
- **Impacto desagregado de impuestos y costos:** el efecto timing no desglosa impuestos y costos; los posibles costos e impuestos pueden mostrarse por separado en el P&L período.
- **Calidad intrínseca de los activos:** puede darse un efecto timing alto con un activo de baja calidad si compras justo antes de un rebote temporal. Comprueba siempre la [TWRR](twrr.md) para juzgar la calidad del activo.

---

## 🖥️ Integración en la interfaz y uso en el panel
LibreFolio muestra el efecto timing en la tarjeta **Rentabilidades** del panel. Esta tarjeta reúne los indicadores clave de la rentabilidad de tu inversión:

- **efecto timing:** diferencia entre la MWRR acumulada y la TWRR acumulada, que muestra cómo afectaron tus flujos de efectivo a tus rentabilidades.
- **ROI simple:** rentabilidad porcentual intuitiva para el período. Es útil para una comprobación rápida del rendimiento, pero no tiene en cuenta el momento de los flujos de efectivo con la misma precisión que la MWRR.
- **TWRR acumulada:** rentabilidad de la estrategia subyacente, neutralizando el impacto de los flujos de efectivo.
- **MWRR acumulada:** rentabilidad de tu capital real, teniendo en cuenta los flujos de efectivo.
- **MWRR anualizada:** la tasa compuesta anualizada de crecimiento de tu dinero.

!!! note "Ayuda sobre la información emergente"

    Si es positivo, los depósitos y retiros se produjeron en momentos favorables y mejoraron tu rentabilidad en comparación con la estrategia pura. Si es negativo, se produjeron en momentos desfavorables.

---

## 🔗 Métricas de rendimiento relacionadas

- **[ROI simple](roi.md):** Mide la ganancia o pérdida porcentual absoluta en relación con el capital invertido.
- **[TWRR](twrr.md):** Mide la rentabilidad de la estrategia o los activos subyacentes, ignorando el momento de los flujos de efectivo del inversor.
- **[MWRR](mwrr.md):** Mide la rentabilidad del capital del inversor, teniendo en cuenta tanto el rendimiento de los activos como el momento de los flujos de efectivo.
- **[P&L período](period-pnl/index.md):** Mide la ganancia o pérdida absoluta en moneda fiduciaria generada por la cartera dentro del intervalo de tiempo seleccionado.
- **[Resumen de métricas de rendimiento](../index.md):** Todas las métricas de rendimiento de un vistazo.
