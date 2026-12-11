# 📊 Métricas de riesgo

Las métricas de riesgo proporcionan **medidas cuantitativas** del riesgo de una cartera. Cada métrica captura un aspecto diferente de la incertidumbre, y ninguna métrica por sí sola cuenta toda la historia. Usar varias métricas en conjunto ofrece una visión integral del riesgo de la cartera.

---

## 🧭 Las cuatro preguntas {: #the-four-questions }

Cada página de esta sección existe para responder a una de cuatro preguntas, o para describir el otro lado de la primera: cómo se mueve una serie cuando no está cayendo. Una métrica se gana su lugar al responder a una de ellas; dos páginas transversales explican cómo se calculan las respuestas y hasta qué punto se puede confiar en ellas. Las dos tablas que aparecen más abajo comparan en paralelo las cuatro más conocidas de estas métricas y sugieren cuándo recurrir a cada una.

### 📉 ¿Cuánto puede doler? {: #how-much-can-it-hurt }

| Métrica | Qué pregunta responde |
|--------|-----------------|
| **[Caída máxima](max-drawdown.md)** | La mayor caída de pico a valle de la curva de rentabilidad compuesta antes de un nuevo pico: la peor caída que un inversor realmente habría vivido. |
| **[Caída actual](current-drawdown.md)** | Cuánto por debajo de su propio máximo histórico se encuentra una cartera en este momento, en contraposición a la peor caída que haya sufrido. |
| **[Caída en riesgo](drawdown-at-risk.md)** | La caída en riesgo aplica la idea de cuantil a las caídas en lugar de a las rentabilidades: es la profundidad de caída que no debería superarse en un nivel de confianza elegido. |
| **[Caída en riesgo condicional](conditional-drawdown-at-risk.md)** | La caída en riesgo condicional promedia las caídas que sí superaron el umbral de caída en riesgo, y responde hasta qué punto se profundiza la caída una vez superado ese punto. |
| **[Índice de Ulcer](ulcer-index.md)** | El índice de Ulcer combina cuánto cae una cartera con cuánto tiempo permanece abajo, de modo que una caída leve que persiste puede puntuar peor que una pronunciada que se recupera rápidamente. |
| **[Valor en riesgo](value-at-risk/index.md)** | Una pregunta deliberadamente acotada: en un horizonte dado y a un nivel de confianza elegido, ¿cuál es la pérdida que no debería superarse? |
| **[VaR condicional](conditional-value-at-risk.md)** | El VaR condicional toma el relevo exactamente donde se detiene el valor en riesgo: la pérdida promedio en los casos en que el umbral de valor en riesgo sí se superó. |
| **[Peor realización](worst-realization.md)** | La rentabilidad de un solo período menos favorable observada realmente en el historial disponible: un hecho observado, no una estimación. |

*Las cinco primeras leen la **trayectoria** que la cartera realmente siguió; las tres últimas leen la **distribución** de sus rentabilidades. Si se altera el orden de esas rentabilidades, las tres últimas no cambian, mientras que las cinco primeras pueden cambiar por completo.*

La pestaña Riesgo del Panel plantea la misma pregunta en [un bloque propio](../../../user/dashboard/risk/hurt.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="El bloque ¿Cuánto puede doler? de la pestaña Riesgo del Panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📈 ¿Cómo se mueve? {: #how-does-it-move }

Las contrapartes positivas de las medidas anteriores, leídas en los mismos días: los mejores momentos del período y cómo era un día corriente.

| Métrica | Qué pregunta responde |
|--------|-----------------|
| **[La forma de los días](return-shape.md)** | El mejor día, los mejores 30 días y el mayor repunte; la proporción de días positivos, el día medio al alza y el día medio a la baja, y la racha positiva más larga; cuánto por debajo de su máximo se situó la serie en promedio; cuán gruesas son sus colas; y cuándo cada uno de estos datos está en blanco. |
| **[Ganancias frente a pérdidas (Omega)](omega-ratio.md)** | Por cada euro perdido por debajo de la tasa libre de riesgo, cuántos se ganaron por encima de ella: la cifra principal del bloque, comparada con 1×. |

La pestaña Riesgo del Panel plantea la misma pregunta en [un bloque propio](../../../user/dashboard/risk/move.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-move" alt="El bloque ¿Cómo se mueve? de la pestaña Riesgo del Panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🧩 ¿Estoy diversificado? {: #am-i-diversified }

| Métrica | Qué pregunta responde |
|--------|-----------------|
| **[Correlación](correlation.md)** | Cómo se mueven las posiciones entre sí, razón por la cual la diversificación depende de cómo se comportan juntas las posiciones y no de cuántas haya. |
| **[Contribución al riesgo](risk-contribution.md)** | Cómo se atribuye el riesgo total de la cartera a las posiciones individuales: lo que aporta cada posición generalmente no coincide con la proporción que representa de la cartera. |
| **[Concentración](concentration.md)** | Hasta qué punto el peso de una cartera se concentra en unas pocas posiciones, lo que ofrece una lectura que un simple recuento de posiciones no puede proporcionar. |

La pestaña Riesgo del Panel plantea la misma pregunta en [un bloque propio](../../../user/dashboard/risk/diversification.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="El bloque ¿Estoy tan diversificado como creo? de la pestaña Riesgo del Panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### ⚖️ ¿Me pagan por el riesgo? {: #am-i-paid-for-the-risk }

| Métrica | Qué pregunta responde |
|--------|-----------------|
| **[Volatilidad](volatility.md)** | La dispersión de las rentabilidades: cuánto fluctúa el valor y el componente básico de casi todas las demás métricas de riesgo. |
| **[Ratio de Sharpe](sharpe-ratio.md)** | Cuánta rentabilidad excedente se obtuvo por unidad de volatilidad total. |
| **[Ratio de Sortino](sortino-ratio.md)** | La misma comparación, con solo la volatilidad a la baja en el denominador. |
| **[Beta y rendimiento activo](beta-active-return.md)** | Con qué fuerza tiende una cartera a seguir a su índice de referencia, y qué parte del resultado no explica el índice de referencia. |
| **[Selección del índice de referencia](benchmark-selection.md)** | Toda cifra relativa a un índice de referencia hereda el índice de referencia frente al que se midió, por lo que la elección de la comparación forma parte del propio veredicto. |

La pestaña Riesgo del Panel plantea la misma pregunta en [un bloque propio](../../../user/dashboard/risk/paid.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="El bloque ¿Me están pagando por este riesgo? de la pestaña Riesgo del Panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🎲 ¿Y si…? {: #what-if }

| Métrica | Qué pregunta responde |
|--------|-----------------|
| **[Repetición histórica](historical-replay/index.md)** | Qué harían los movimientos de un episodio pasado real a la cartera tal como está compuesta hoy. |
| **[Choque hipotético](hypothetical-shock.md)** | Sustituye el episodio histórico por uno elegido, lo que permite probar un escenario que el historial disponible nunca contuvo. |
| **[Modos de simulación](simulation-modes/index.md)** | Cada modo se basa en sus propios supuestos, y esos supuestos determinan tanto lo que sus resultados no pueden decir como lo que sí pueden decir. |

La pestaña Riesgo del Panel plantea la misma pregunta en [un bloque propio](../../../user/dashboard/risk/what-if.md):

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="El bloque ¿Qué pasa si…? de la pestaña Riesgo del Panel"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔧 Método {: #method }

| Página | Qué pregunta responde |
|------|-----------------|
| **[Anualización observada](observed-annualization.md)** | Cómo una cifra por período se convierte en anual, con el número de períodos por año medido a partir de los datos en lugar de suponerse de antemano. |
| **[Calidad de datos](data-quality/index.md)** | Una cifra de riesgo es tan fiable como las observaciones que la respaldan, por lo que la cantidad y la actualidad de los datos subyacentes forman parte de la lectura del resultado. |

---

## 📋 Resumen comparativo {: #comparative-overview }

| Métrica | Qué mide | Fórmula | Rango | Detalles |
|--------|-----------------|---------|-------|---------|
| **[Ratio de Sharpe](sharpe-ratio.md)** | Rentabilidad ajustada al riesgo (volatilidad total) | $\frac{R_p - R_f}{\sigma_p}$ | $(-\infty, +\infty)$ | [📖](sharpe-ratio.md) |
| **[Ratio de Sortino](sortino-ratio.md)** | Rentabilidad ajustada al riesgo (solo a la baja) | $\frac{R_p - R_f}{\sigma_d}$ | $(-\infty, +\infty)$ | [📖](sortino-ratio.md) |
| **[Caída máxima](max-drawdown.md)** | Peor caída de pico a valle | $\frac{Trough - Peak}{Peak}$ | $[-100\%, 0\%]$ | [📖](max-drawdown.md) |
| **[Volatilidad](volatility.md)** | Dispersión de las rentabilidades | $\sigma = \sqrt{\text{Var}(R)}$ | $[0, +\infty)$ | [📖](volatility.md) |

---

## 🔑 Cuándo usar cada métrica {: #when-to-use-each-metric }

| Escenario | Mejor métrica | Por qué |
|----------|-------------|-----|
| Comparar dos fondos | **Ratio de Sharpe** | Normaliza la rentabilidad por el riesgo total |
| Distribuciones de rentabilidad asimétricas | **Ratio de Sortino** | Solo penaliza la volatilidad a la baja |
| Planificación del peor escenario | **Caída máxima** | Muestra el punto de máximo dolor |
| Evaluación general del riesgo | **Volatilidad** | Base para todas las demás métricas |
| Optimización de cartera | **Las cuatro** | Cada una captura una dimensión diferente |

---

## ⚠️ Errores comunes {: #common-pitfalls }

!!! warning "Limitaciones"

    - **Las métricas históricas ≠ riesgo futuro**: la volatilidad pasada puede no predecir la volatilidad futura
    - **Supuesto de distribución normal**: Sharpe y Sortino asumen que las rentabilidades son aproximadamente normales; las rentabilidades financieras tienen colas gruesas
    - **Sensibilidad a la ventana de observación**: las métricas cambian significativamente según la ventana temporal
    - **Dependencia del índice de referencia**: Sharpe, Sortino, Omega y la semidesviación dependen de la tasa libre de riesgo, que cambia con el tiempo, mientras que LibreFolio aplica una tasa fija a toda la ventana; consulte [La tasa libre de riesgo](sharpe-ratio.md#risk-free-rate)

---

## 🔗 Relacionado {: #related }

- 🔀 **[Diversificación](../../portfolio-theory/diversification.md)** — Cómo funciona matemáticamente la reducción del riesgo
- ⚖️ **[Asignación de activos](../../portfolio-theory/asset-allocation.md)** — Usar métricas de riesgo para guiar la asignación
- 📈 **[Rentabilidades y tasas de crecimiento](../../fundamentals/returns.md)** — El lado de la «rentabilidad» de la relación riesgo-rentabilidad
