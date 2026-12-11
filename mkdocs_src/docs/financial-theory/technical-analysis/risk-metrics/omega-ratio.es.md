# ➗ Ganancias frente a pérdidas (Omega)

El ratio Omega pone todo lo que una serie ganó por encima de un umbral frente a todo lo que perdió por debajo de él. Responde a una pregunta que un inversor se hace sin necesidad de estadística: *por cada euro perdido en los días malos, ¿cuántos se ganaron en los buenos?*

A diferencia del [ratio de Sharpe](sharpe-ratio.md) y del [ratio de Sortino](sortino-ratio.md), no divide una media entre una dispersión. Compara dos sumas de los mismos rendimientos, cortadas en un mismo umbral, y por eso lee la distribución **completa** —el tamaño de cada ganancia y de cada pérdida— y no sus dos primeros momentos.

---

## 🔢 Fórmula {: #formula }

Para $N$ rendimientos por periodo $r_1, \dots, r_N$ y un umbral por periodo $\tau$:

$$
\Omega(\tau) = \frac{\sum_{i=1}^{N} \max(r_i - \tau,\ 0)}{\sum_{i=1}^{N} \max(\tau - r_i,\ 0)}
$$

El numerador suma cuánto subió cada observación **por encima** del umbral; el denominador suma cuánto cayó cada una
**por debajo** de él. Una observación exactamente sobre el umbral no suma nada a ninguno de los dos lados. Esto es lo que calcula `omega_ratio()`,
en `backend/app/services/risk/metrics.py`.

### 🎯 El umbral {: #threshold }

El umbral no se elige en cada análisis. Es la **tasa libre de riesgo** del lector: la misma tasa en todas las páginas de
riesgo, la que usan el [ratio de Sortino](sortino-ratio.md) y la semidesviación; véase
[La tasa libre de riesgo](sharpe-ratio.md#risk-free-rate).

El motor lo recibe como el parámetro `target_annual_return`, una tasa **anual efectiva** $R_f$, y lo convierte en una tasa por periodo efectiva mediante el factor de anualización observado $f$ de la serie:

$$
\tau = (1 + R_f)^{1/f} - 1
$$

Esta es la misma conversión que la del ratio de Sharpe y la del ratio de Sortino, mediante la misma función (`daily_risk_free_rate`), de modo que
las tres medidas aplican una misma tasa sobre un mismo periodo; véase [Anualización observada](observed-annualization.md) para $f$.

!!! info "El ratio en sí no está anualizado"

    El factor $f$ entra **solo** a través de $\tau$. Ambas sumas se toman sobre las mismas observaciones, así que su ratio es un
    número puro sin unidad de tiempo: no hay nada que escalar por $\sqrt{f}$ ni por $f$.

    Por tanto, dos Omega medidos sobre ventanas de distinta longitud son directamente comparables como ratios, aunque la
    ventana más corta es la menos fiable.

Con la tasa por defecto del 0%, $\tau = 0$, y la fórmula simplemente divide la suma de las ganancias entre la suma de las pérdidas.

!!! example "Ejemplo numérico"

    Cinco rendimientos diarios: $+2\%$, $-1\%$, $+1\%$, $-0.5\%$, $+0.5\%$, con una tasa libre de riesgo del 0%.

    $$
    \Omega = \frac{2 + 1 + 0.5}{1 + 0.5} = \frac{3.5}{1.5} \approx 2.33
    $$

    Por cada 1 perdido en los dos días malos, se ganaron unos 2,33 en los tres buenos.

---

## 💡 Cómo leerlo {: #interpretation }

El valor de referencia es **1×**: las ganancias por encima del umbral igualan a las pérdidas por debajo.

| Omega | Qué significa el valor |
|---|---|
| $< 1$ | Las pérdidas por debajo del umbral superaron a las ganancias por encima: en conjunto, la serie rindió peor que la tasa libre de riesgo |
| $= 1$ | Ganancias y pérdidas se equilibraron exactamente: el rendimiento medio es igual al umbral |
| $> 1$ | Las ganancias superaron a las pérdidas: *1,25×* significa 1,25 ganados por encima del umbral por cada 1 perdido por debajo |

La aplicación escribe la cifra como un múltiplo con dos decimales —*1,25×*— y la frase del bloque la lee como *por cada 1
perdido en los días malos, se ganaron 1,25 en los buenos*.

Con una tasa libre de riesgo distinta de cero, la frase nombra la tasa que
usó la respuesta: un «día malo» es entonces cualquier día por debajo de esa tasa, no solo un día en que se perdió dinero.

El ratio nunca es negativo (ambas sumas son no negativas) y no tiene cota superior: una serie cuyos pocos déficits son
minúsculos puede arrojar un Omega muy grande. Es una lectura verdadera del periodo, pero de un denominador pequeño: el caso que conviene
mirar dos veces.

---

## 🔗 Relación con el ratio de Sortino y con la semidesviación {: #relation-to-sortino }

Omega y el ratio de Sortino comparten su umbral y, a través de él, su signo. Dividiendo el numerador y el denominador de $\Omega$ entre $N$ y reordenando se obtiene:

$$
\Omega - 1 = \frac{\sum_i (r_i - \tau)}{\sum_i \max(\tau - r_i,\ 0)} = \frac{\bar r - \tau}{LPM_1(\tau)}
\qquad\text{donde}\qquad
LPM_1(\tau) = \frac{1}{N}\sum_{i=1}^{N} \max(\tau - r_i,\ 0)
$$

El ratio de Sortino tiene el **mismo numerador** sobre una medida distinta de los déficits:

$$
So = \frac{\bar r - \tau}{\sqrt{LPM_2(\tau)}}\cdot\sqrt{f}
\qquad\text{donde}\qquad
LPM_2(\tau) = \frac{1}{N}\sum_{i=1}^{N} \min(r_i - \tau,\ 0)^2
$$

y $\sqrt{LPM_2(\tau)}\cdot\sqrt{f}$ es la semidesviación anualizada, la [desviación a la baja](sortino-ratio.md#downside-deviation) que publican tanto el ratio de Sortino como el bloque «¿Cómo se mueve?».

De ello se siguen tres consecuencias exactas:

- **El mismo signo.** $\Omega > 1$ exactamente cuando el ratio de Sortino es positivo, $\Omega = 1$ exactamente cuando es cero, y $\Omega < 1$ exactamente cuando es negativo.
- **El mismo caso en blanco.** Ambos quedan indefinidos en un solo caso: ninguna observación por debajo del umbral. El código comprueba ese caso una vez, sobre la semidesviación (`_no_downside`), para ambas medidas, de modo que la aplicación nunca muestra un ratio de Sortino ausente junto a un Omega enorme.
- **Una ponderación distinta de las pérdidas.** $LPM_1$ es el déficit *medio*; $LPM_2$ eleva al cuadrado cada déficit antes de promediar, por lo que unas pocas pérdidas profundas lo dominan.

    Dos series con el mismo rendimiento medio en exceso y el mismo total de déficits tienen el mismo Omega; aquella cuyos
    déficits se concentran en unos pocos días grandes tiene el ratio de Sortino más bajo. Leídos en conjunto, ambos ratios indican si las pérdidas fueron muchas
    y pequeñas o pocas y grandes.

---

## 📍 Dónde aparece {: #where-it-appears }

| Superficie | Qué muestra | Calculado por |
|---|---|---|
| Pestaña de Riesgo, bloque «¿Cómo se mueve?» | La tarjeta *Cómo fueron los días* (nombre técnico *Ganancias frente a pérdidas · Omega*), y la frase principal del bloque | `historical_kpi` (campo `omega_ratio`), sobre la serie del ámbito |
| Pestaña de Correlación, tabla «¿Cómo se movió cada uno?» | La columna *Ganancias / pérdidas*, un valor por cada activo seleccionado | `asset_set_kpi`, un `omega_ratio` por elemento |
| Gráfico del activo, señal **Ganancias / pérdidas móviles (Omega)** | Una línea del ratio sobre una ventana móvil, con una línea de referencia en **1×** (*Ganancias = pérdidas*) | Señal `RISK_ROLLING_OMEGA` (`rolling_omega_values`) |

En la pestaña de Riesgo, la serie es la histórica que leen las tarjetas de «¿Cuánto puede doler?»:

- el rendimiento ponderado por tiempo en una cartera o un bróker;
- los rendimientos de precio de un activo;
- los pesos de hoy reproducidos, en una cartera reducida a algunos de sus activos —véase la página de
  [caída máxima](max-drawdown.md#formula).

En la pestaña de Correlación, cada activo se mide con sus propios rendimientos de precio sobre el calendario compartido de la selección.

### 📈 La señal móvil {: #rolling-signal }

La señal del gráfico aplica la misma fórmula a cada ventana de $w$ rendimientos de precio consecutivos —90 por defecto, entre 2
y 500— y representa el resultado al final de cada ventana. Su umbral es la tasa libre de riesgo del lector, compartida con las
páginas de riesgo (el parámetro se declara con `x-control: "risk_free_rate"`), no un campo de la señal.

- Una ventana **sin ningún rendimiento por debajo del umbral** no tiene valor en ese punto (`null`, nunca un número de relleno), y la señal lleva la advertencia `undefined_metric_window` con el número de ventanas indefinidas. Solo cuando **todas** las ventanas son indefinidas la señal no está disponible en su conjunto.
- El eje empieza en 0 y el nivel de referencia se sitúa en **1×**: por encima de él, la ventana ganó más de lo que perdió.
- Con una ventana corta sobre un tramo tranquilo, el denominador puede contener uno o dos déficits pequeños, y la línea se dispara. El pico es aritmética real; fijar la escala del eje a mano devuelve a la vista la región alrededor de 1.

---

## 🎛️ Equivalente en procesamiento de señales: las dos mitades rectificadas, comparadas {: #signal-processing-equivalent }

El Omega móvil divide cada exceso de rendimiento en sus dos partes **rectificadas de media onda**, suma cada una sobre la misma
ventana rectangular y divide una suma entre la otra:

$$
\Omega_t^{(w)} = \frac{\sum_{i} \max(R_i - \tau,\ 0)}{\sum_{i} \max(\tau - R_i,\ 0)}, \qquad i = t-w+1, \dots, t
$$

Así se construye el [RSI](../indicators/rsi.md), sobre rendimientos en lugar de variaciones de precio: con un umbral de cero,
Omega desempeña el papel de su fuerza relativa $RS$. En la escala del RSI, $100\,\Omega / (1 + \Omega)$, el ejemplo
anterior ($\Omega \approx 2.33$) se sitúa en 70, la línea de sobrecompra.

La [página del RSI](../indicators/rsi.md) suaviza cada mitad con la media exponencial de Wilder: la ventana rectangular olvida
de golpe un día grande tras $w$ observaciones, mientras que el RSI lo deja desvanecerse.

---

## ➖ Cuándo queda en blanco {: #when-it-is-blank }

Omega no está definido (`null`, mostrado como «—») cuando **ninguna observación cayó por debajo del umbral**: el denominador es cero,
y un ratio sobre nada no es un número grande sino ningún número.

El resultado lleva entonces la advertencia `omega_undefined`; en la tabla de la pestaña de Correlación, una advertencia de ese código que nombra
los activos afectados. No marca el resultado como parcial: la serie está completa, simplemente nunca cayó por debajo de la
tasa.

Con una tasa libre de riesgo del 0%, esto significa un periodo sin una sola observación perdedora. Con una tasa positiva resulta aún menos frecuente, porque cualquier rendimiento por debajo de la tasa —incluso una pequeña ganancia— es un déficit.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Sensible a un denominador pequeño"

    El ratio solo es tan estable como la suma de los déficits. Sobre una ventana corta, o un periodo tranquilo con pocos días por debajo del umbral, un día malo más puede moverlo mucho. La cifra describe el periodo; no es una propiedad del activo.

!!! warning "Depende del umbral"

    Omega es una función de $\tau$, no un número único: elevar la tasa libre de riesgo traslada ganancias al denominador y baja el ratio. Dos valores de Omega son comparables solo cuando se midieron con la misma tasa, y por eso la aplicación muestra la tasa que usó la respuesta.

!!! warning "Ignora el orden de los días"

    Como el ratio de Sortino y el [valor en riesgo](value-at-risk/index.md), Omega lee la distribución, no la trayectoria: si se barajan los rendimientos, no se mueve. Cuán profundas y cuán largas fueron las caídas es la pregunta de la [caída máxima](max-drawdown.md).

---

## 🔗 Relacionado {: #related }

- 📊 **[Ratio de Sortino](sortino-ratio.md)** — el mismo numerador, sobre la semidesviación
- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — donde se explica la tasa libre de riesgo
- 🌗 **[La forma de los días](return-shape.md)** — las demás medidas de «¿Cómo se mueve?»
- 🗓️ **[Anualización observada](observed-annualization.md)** — el factor que convierte la tasa anual en el umbral
