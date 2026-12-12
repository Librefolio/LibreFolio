# 🌗 La forma de los días

Las medidas de «¿Cómo se mueve?» son la otra cara de «¿Cuánto puede doler?». Donde las medidas de pérdida leen la cola izquierda de una serie —su peor día, su peor mes, su caída más profunda—, estas leen el resto: los mejores momentos del periodo y cómo era un día corriente.

Cada una la calcula el backend a partir de la misma serie de rentabilidades, sobre los mismos días, igual que las medidas de pérdida que la acompañan. Las funciones compartidas están en `backend/app/services/risk/metrics.py` (`return_shape()` y sus auxiliares, `largest_rally()`, `best_horizon_window()`) y en `backend/app/services/risk/acquired.py` (`best_realization()`, `average_drawdown()`).

---

## 🧭 De dónde salen las cifras {: #where-the-figures-come-from }

Ninguna analítica propia las calcula. Son campos de las respuestas que las medidas de pérdida ya necesitan:

| Respuesta | Una serie (pestaña Riesgo) | Una fila por activo (pestaña Correlación) | Campos |
|---|---|---|---|
| KPI históricos | `historical_kpi` | `asset_set_kpi` | `best_realization` (+ fecha), `positive_observation_share`, `mean_positive_return`, `mean_negative_return`, `longest_positive_run_*`, `omega_ratio`, `downside_deviation`, `extreme_day_ratio` |
| Caída | `drawdown_summary` | `asset_set_drawdown` | `largest_rally` (+ fechas y duración), `average_drawdown` |
| Valor en riesgo a 30 días | `historical_var` | `asset_set_var` | `best_horizon` |

En la pestaña Riesgo, la serie es la del ámbito: la rentabilidad ponderada por tiempo de una cartera o un bróker, las rentabilidades de precio de un activo. En la pestaña Correlación, cada activo se mide con sus propias rentabilidades de precio, sobre el calendario que comparten los activos seleccionados.

!!! info "Dos puntos de referencia"

    - **En torno a cero**: las medidas que cuentan días —el mejor día, la proporción de días positivos, el día medio al alza y a la
      baja, la racha positiva—. Una ganancia es una rentabilidad por encima de $0$.
    - **En torno a la tasa libre de riesgo del lector**: las ganancias frente a las pérdidas (Omega) y la semidesviación, como toda medida «de exceso»
      —véase [La tasa libre de riesgo](sharpe-ratio.md#risk-free-rate).

    Con la tasa predeterminada del 0 %, los dos puntos de referencia coinciden.

A lo largo de la página, $r_1, \dots, r_N$ son las rentabilidades del periodo y $W_0 = 1,\ W_t = \prod_{s \le t}(1 + r_s)$ es el índice de crecimiento compuesto que recorre la [caída máxima](max-drawdown.md).

---

## ☀️ El mejor día {: #best-day }

$$
r_{best} = \max_{i} r_i
$$

La mejor rentabilidad del periodo, junto con su fecha. Si hay rentabilidades iguales, se informa la más temprana. Es la gemela de la [Peor realización](worst-realization.md): un hecho observado, no una estimación.

**En blanco** («—») cuando ninguna observación ganó: $r_{best} \le 0$ no es un «mejor día» en el sentido que le da la tarjeta, e informarlo señalaría un día que perdió o se quedó igual. La advertencia es `best_realization_undefined`, que también deja en blanco el día medio al alza y la racha positiva.

---

## 📆 Los mejores 30 días {: #best-30-days }

$$
R^{(n)}_{best} = \max_{k} \prod_{i=k}^{k+n-1} (1 + r_i) - 1
$$

El mejor tramo compuesto de 30 días naturales que la serie atravesó realmente, con su primera y su última fecha. Se lee de las ventanas del [Valor en riesgo](value-at-risk/index.md) a 30 días (`best_horizon`, la contraparte de su `worst_horizon`).

Los 30 días se convierten en $n = \max(1, \operatorname{round}(30 f / 365))$ observaciones según el [factor de anualización observado](observed-annualization.md) $f$ de la serie —21 en una serie cotizada en días hábiles, 30 en una cotizada todos los días naturales—, y se compone cada secuencia de $n$ rentabilidades consecutivas. Si hay ventanas iguales, se informa la más temprana.

**No se trunca a cero**: en un periodo en el que todos los tramos de 30 días perdieron, el mejor también perdió, y la cifra es negativa. Esa es la realidad del periodo, no un valor faltante.

**En blanco** cuando el propio valor en riesgo a 30 días no está disponible: menos de 20 ventanas compuestas, es decir, $N < n + 19$ rentabilidades. No tiene un código de advertencia propio: la respuesta que llevaría la ventana es la que informa de historial insuficiente.

Las ventanas se solapan, así que la salvedad de la [página del valor en riesgo](value-at-risk/index.md#limitations) también se aplica aquí.

---

## 🚀 El mayor repunte {: #largest-rally }

$$
\text{Repunte} = \max_{t} \left( \frac{W_t}{\min_{s < t} W_s} - 1 \right)
$$

La mayor subida desde un mínimo hasta un máximo **posterior**, medida sobre el mismo índice compuesto que la [caída máxima](max-drawdown.md): la contraparte de la peor caída.

El resultado incluye la fecha del mínimo, la fecha del máximo y los días naturales entre ambos; si hay repuntes iguales, se informa el más temprano. El mínimo puede ser el punto de partida del índice, el día anterior a la primera rentabilidad.

Como se mide sobre rentabilidades, un depósito no constituye un repunte: en una cartera, el índice es la rentabilidad ponderada por tiempo, que el dinero que entra y sale no eleva.

**Nunca queda en blanco.** Una serie que nunca subió desde ningún mínimo informa de un repunte de exactamente $0$, sin fechas y con una duración de cero: un cero medido, no una cifra faltante. Un valor de cero (una pérdida total) no puede ser el mínimo desde el que parte un repunte.

---

## ➕ Días positivos {: #positive-days }

$$
p = \frac{\#\{\, i : r_i > 0 \,\}}{N}
$$

La proporción de observaciones con ganancia. Un día en **exactamente cero** no cuenta como positivo: en un instrumento tranquilo, o allí donde un precio no cambia respecto de la observación anterior, esos días pueden ser numerosos, y contarlos inflaría la proporción.

**Nunca queda en blanco**: una serie sin ningún día con ganancia tiene una proporción de $0$.

---

## ⚖️ El día medio al alza y a la baja {: #average-day }

$$
\bar r_{+} = \frac{1}{N_{+}} \sum_{r_i > 0} r_i,
\qquad
\bar r_{-} = \frac{1}{N_{-}} \sum_{r_i < 0} r_i
$$

donde $N_{+}$ y $N_{-}$ son el número de observaciones con ganancia y con pérdida. Cada una es la media únicamente de sus propios días; los días en exactamente cero no entran en ninguna. Leídas junto con la proporción de días positivos, distinguen una serie que gana a menudo y poco de otra que gana rara vez y mucho.

**En blanco** cuando su lado está vacío: si no hay ningún día con ganancia, $\bar r_{+}$ queda en blanco (advertencia `best_realization_undefined`); si no hay ningún día con pérdida, $\bar r_{-}$ queda en blanco (advertencia `average_loss_undefined`).

---

## 🔁 La racha positiva más larga {: #positive-streak }

La racha más larga de observaciones **consecutivas** con ganancia, con su primera y su última fecha. Un día en exactamente cero rompe la racha; si hay rachas iguales, se informa la más temprana.

La longitud se cuenta en observaciones de la serie: en una serie cotizada en días hábiles, el fin de semana entre el viernes y el lunes no rompe una racha, porque no contiene ninguna observación.

**En blanco** si no hay ninguna observación con ganancia (advertencia `best_realization_undefined`).

---

## 🌊 Por debajo del pico, en promedio {: #average-drawdown }

$$
ADD = \frac{1}{N} \sum_{t=1}^{N} DD_t,
\qquad
DD_t = \frac{W_t - \max_{\tau \le t} W_\tau}{\max_{\tau \le t} W_\tau}
$$

La caída media: la media de la curva bajo el pico, sobre el mismo índice compuesto que la [caída máxima](max-drawdown.md), el [índice de Ulcer](ulcer-index.md) y los cuantiles de caída. Donde el máximo informa del único punto más profundo, esta promedia **todos** los días: la medida de un periodo pasado bajo el pico, no la de una sola caída grave.

Es un número no positivo. La suma abarca también el punto de partida del índice, donde la caída es cero, pero se divide por el número de rentabilidades $N$, el mismo divisor que usa el índice de Ulcer.

**Nunca queda en blanco**: una serie que nunca cayó por debajo de un pico anterior informa $0$.

---

## 📉 La semidesviación {: #semi-deviation }

La volatilidad de las observaciones **por debajo de la tasa libre de riesgo**, anualizada: el denominador del ratio de Sortino, que se publica por separado. Su fórmula y la elección de convención (en torno a un umbral, sobre $N$) están en la página del Sortino; véase [Desviación a la baja](sortino-ratio.md#downside-deviation).

La aplicación la muestra junto a la volatilidad de la misma serie —*9,8 % a la baja · de una oscilación del 13,9 %*— porque la comparación es la lectura: cuando las rentabilidades son simétricas en torno al umbral, la semidesviación es aproximadamente $1/\sqrt{2} \approx 71\%$ de la volatilidad; muy por debajo de eso, las caídas fueron más ligeras que las subidas; por encima, más pesadas.

**Nunca queda en blanco**: sin nada por debajo del umbral es $0$, que es precisamente el caso que deja sin definir el Sortino y el Omega.

---

## ➗ Ganancias frente a pérdidas {: #omega }

El titular del bloque: la suma de las ganancias por encima de la tasa libre de riesgo dividida entre la suma de los déficits por debajo de ella, leída frente a **1×**. Tiene su propia página; véase [Ganancias frente a pérdidas (Omega)](omega-ratio.md).

**En blanco** cuando ninguna observación quedó por debajo del umbral (advertencia `omega_undefined`).

---

## 🎲 Días extremos {: #extreme-days }

$$
\text{Días extremos} = \frac{K}{3},
\qquad
K = \frac{m_4}{m_2^{2}},
\qquad
m_k = \frac{1}{N} \sum_{i=1}^{N} (r_i - \bar r)^k
$$

$K$ es la **curtosis de Pearson** de las rentabilidades, a partir de momentos poblacionales: el valor que SciPy devuelve como `kurtosis(x, fisher=False)` con su estimador sesgado predeterminado, no la curtosis en exceso $K - 3$. Una distribución normal tiene $K = 3$, así que la cifra se lee como **1×** en una curva de campana. La calcula `extreme_day_ratio()`.

La aplicación interpreta la cifra como *cuánto más a menudo se dieron días muy grandes, al alza o a la baja, de lo que daría una curva de campana*.

Esa es la intuición, y la dirección es correcta, pero no es un cociente literal de recuentos: la curtosis es el peso de la cuarta potencia de las desviaciones respecto de la varianza al cuadrado, así que mide cuánta de la dispersión se sitúa en las **colas** en lugar de cerca de la media.

- **1×** — colas como las de una distribución normal de la misma volatilidad
- **por encima de 1×** — colas más gruesas: los movimientos grandes, en cualquier dirección, concentran más varianza de la que permitiría una curva de campana; las rentabilidades diarias de renta variable suelen situarse muy por encima de 1
- **por debajo de 1×** — colas más finas que una curva de campana; por ejemplo, $0.6\times$ para rentabilidades repartidas uniformemente en un intervalo, $\approx 0.33\times$ para una serie que solo alterna entre dos valores

La cifra es simétrica: no indica si los días extremos fueron ganancias o pérdidas. Para saber de qué lado cayeron, compare el mejor día con la [Peor realización](worst-realization.md).

**En blanco** cuando la serie no se mueve: menos de dos observaciones, o una desviación estándar muestral indistinguible de cero, la misma prueba que deja indefinido el ratio de Sharpe (advertencia `extreme_day_ratio_undefined`).

---

## ➖ Cuando una cifra queda en blanco {: #when-blank }

Una cifra en blanco nunca es un cero. La aplicación muestra «—» con el motivo, leído de la advertencia que lleva la respuesta; ninguna de estas advertencias marca el resultado como parcial, porque una serie que nunca ganó, nunca perdió o nunca se movió está completa, solo que está hecha así.

| Advertencia | Deja en blanco | Condición |
|---|---|---|
| `best_realization_undefined` | Mejor día, día medio al alza, racha positiva | Ninguna observación por encima de cero |
| `average_loss_undefined` | Día medio a la baja | Ninguna observación por debajo de cero |
| `omega_undefined` | Ganancias frente a pérdidas | Ninguna observación por debajo de la tasa libre de riesgo |
| `extreme_day_ratio_undefined` | Días extremos | La serie no se mueve |

En la tabla de la pestaña Correlación, cada una de estas es una advertencia que nombra los activos a los que afecta. Los mejores 30 días no tienen un código propio (quedan en blanco cuando el valor en riesgo a 30 días no está disponible); la proporción de días positivos, la semidesviación, el mayor repunte y la caída media siempre están definidos.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Hechos de un periodo, no propiedades del activo"

    El mejor día, los mejores 30 días y el mayor repunte son episodios observados aislados. Un periodo diferente mostraría otros, y un periodo corto puede simplemente no contener el tipo de día por el que se pregunta.

!!! warning "No aditivos entre horizontes"

    Un día, 30 días y el periodo completo son horizontes distintos: el mejor día, los mejores 30 días y el mayor repunte no están pensados para sumarse ni compararse entre sí, solo entre sujetos medidos durante el mismo periodo.

---

## 🔗 Relacionado {: #related }

- ➗ **[Ganancias frente a pérdidas (Omega)](omega-ratio.md)** — el titular del bloque
- 📊 **[Ratio de Sortino](sortino-ratio.md)** — la semidesviación y su convención
- 📉 **[Caída máxima](max-drawdown.md)** — la curva que recorren el repunte y la caída media
- 🔻 **[Peor realización](worst-realization.md)** — la gemela del mejor día
- 📉 **[Valor en riesgo](value-at-risk/index.md)** — las ventanas de 30 días de las que se leen los mejores 30 días
