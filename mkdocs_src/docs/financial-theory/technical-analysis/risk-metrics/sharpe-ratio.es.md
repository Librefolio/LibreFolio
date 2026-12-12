# 📐 Ratio de Sharpe

El ratio de Sharpe es la métrica de **rentabilidad ajustada al riesgo** más utilizada. Mide cuánta rentabilidad excedente se recibe por unidad de volatilidad total.

---

## 🔢 Fórmula {: #formula }

$$
S = \frac{R_p - R_f}{\sigma_p}
$$

donde:

- $R_p$ = rentabilidad de la cartera (anualizada)
- $R_f$ = tasa libre de riesgo (p. ej., la tasa de las letras del Tesoro)
- $\sigma_p$ = desviación estándar de la cartera (anualizada)

!!! info "Cómo entra la tasa en el cálculo"

    La tasa libre de riesgo se proporciona como una tasa **anual efectiva** y se convierte a una tasa **efectiva por período** antes de usarla:

    $$
    r_{period} = (1 + r_{annual})^{1/f} - 1
    $$

    donde $f$ es el mismo factor de anualización que escala la volatilidad, medido a partir de los datos observados — véase [Anualización](#annualization). Esa tasa por período se resta de cada rentabilidad del período, y las rentabilidades excedentes resultantes son la base sobre la que se construye el ratio.

    - **Compartir $f$ con la volatilidad** mantiene el numerador y el denominador en el mismo período: una tasa de días
      calendario aplicada a rentabilidades de días bursátiles subestimaría el cargo y favorecería artificialmente al ratio.
    - **La conversión tiene en cuenta la capitalización**: un simple $r_{annual}/f$ trataría la tasa como si no se capitalizara
      durante el año.

---

## 🏦 La tasa libre de riesgo {: #risk-free-rate }

El lector establece **una única tasa anual fija**, en el campo de tasa de cada página de riesgo: bajo la línea del período en la pestaña de Riesgo de un único activo, junto al selector de índice de referencia en las demás. Su valor es del 0% hasta que se establece. El valor se guarda en el navegador, por cuenta, y viaja con cada solicitud: el backend no almacena nada.

### 🎯 Un único umbral para todas las medidas de exceso {: #one-threshold }

El mismo valor se usa allí donde una medida pregunta «¿por encima de qué?»:

| Medida | Papel de la tasa | Parámetro del motor |
|---|---|---|
| [Ratio de Sharpe](#formula) | $R_f$, restada de cada rentabilidad | `risk_free_annual_rate` |
| [Ratio de Sortino](sortino-ratio.md) | El umbral del numerador y de la desviación a la baja | `target_annual_return` |
| [Ganancias frente a pérdidas (Omega)](omega-ratio.md) | El corte entre ganancias y déficits | `target_annual_return` |
| Semidesviación ([desviación a la baja](sortino-ratio.md#downside-deviation)) | El nivel por debajo del cual una rentabilidad cuenta como déficit | `target_annual_return` |

El motor declara los dos parámetros por separado; la aplicación rellena ambos a partir de la única tasa, de modo que un ratio de Sharpe y el de Sortino que lo acompaña nunca aplican dos tasas distintas.

Las tres señales móviles del gráfico del activo que toman una tasa — **Ratio de Sharpe móvil**, **Semidesviación móvil** y **Ganancias / Pérdidas móviles (Omega)** — leen el mismo valor: su parámetro de tasa se declara con `x-control: "risk_free_rate"`, por lo que el gráfico muestra la tasa del lector en lugar de un campo.

Las analíticas que toman la tasa — `historical_kpi`, `asset_set_kpi`, `comparison`, `asset_set_comparison` y `asset_risk_return` — reflejan la tasa que se les aplicó en `metadata.risk_free.annual_rate`. Lo que una página escribe como «la tasa utilizada» se lee de ahí, no del campo: entre un cambio y la nueva respuesta, el valor mostrado y el valor del campo difieren.

### 📏 Por qué una tasa a corto plazo y no un bono a largo plazo {: #why-a-short-rate }

La tasa que necesita el ratio es la rentabilidad de una inversión sin **ningún** riesgo durante el período de medición. Lo más cercano que se puede observar es el rendimiento de una letra del Tesoro **a corto plazo** — por ejemplo, el último rendimiento de una letra del Tesoro a 12 meses, o la letra equivalente de la divisa en la que se mide el análisis.

El rendimiento de un bono gubernamental a 10 años no es un sustituto:

- **Paga una prima de plazo.** Mantener un bono a largo plazo expone al inversor al riesgo de tipos de interés: su precio cae cuando suben los rendimientos. Su rendimiento incluye una compensación por ese riesgo, por lo que ya es una rentabilidad con riesgo, no una libre de riesgo.
- **Para un solo país, conlleva riesgo de crédito.** El rendimiento del bono a largo plazo de un único emisor incluye una prima por la posibilidad de que el emisor no pague, prima que una letra a corto plazo de un emisor con alta calificación conlleva en mucha menor medida.
- **Suele situarse por encima de las tasas a corto plazo.** Con una curva de rendimientos con pendiente ascendente — la forma habitual, aunque no la única —, el rendimiento a largo plazo supera el rendimiento de la letra, y usarlo eleva el cargo sobre cada rentabilidad.

El efecto sobre el ratio es directo. El ratio de Sharpe cae aproximadamente en la diferencia entre las dos tasas dividida por la volatilidad anual:

$$
\Delta S \approx -\frac{\Delta R_f}{\sigma_p}
$$

!!! example "Una diferencia de un punto en la tasa"

    Un activo con una volatilidad anual del 14%, medido con una tasa del 3.5% en lugar del 2.5%:

    $$
    \Delta S \approx -\frac{0.035 - 0.025}{0.14} \approx -0.07
    $$

    El activo no cambió; su ratio de Sharpe cayó aproximadamente 0.07 porque el listón con el que se compara se elevó mediante una prima que no está libre de riesgo. (La conversión anterior, que tiene en cuenta la capitalización, da $-0.069$.)

!!! warning "Una constante para toda la ventana"

    La tasa es una única cifra anual fija aplicada a cada día del período, no una serie histórica de tasas. A lo largo de una ventana que abarca distintos regímenes de tasas — años cercanos a cero seguidos de años de tasas altas — es una aproximación, y el ratio la hereda. Establezca la tasa que mejor represente el período que se está midiendo.

---

## 💡 Interpretación {: #interpretation }

| Ratio de Sharpe | Qué significa el valor |
|---|---|
| $< 0$ | La cartera rindió menos que la tasa libre de riesgo durante la ventana: la rentabilidad excedente del numerador es negativa, por lo que ningún nivel de volatilidad puede volver positivo el ratio |
| $0 - 0.5$ | Menos de media unidad de rentabilidad excedente por unidad de volatilidad: la cartera se movió mucho en relación con lo que ese movimiento generó |
| $0.5 - 1.0$ | Entre media unidad y una unidad de rentabilidad excedente por unidad de volatilidad |
| $1.0 - 2.0$ | De una a dos unidades de rentabilidad excedente por unidad de volatilidad: la rentabilidad excedente fue mayor que la volatilidad que la produjo |
| $> 2.0$ | Más de dos unidades de rentabilidad excedente por unidad de volatilidad — poco frecuente en períodos largos, mucho menos en períodos cortos y favorables |

En la pestaña **Riesgo**, el bloque **¿Me están pagando por este riesgo?** da el ratio en su columna *Sharpe*: una fila para
la cartera, una por posición y una para el benchmark cuando no lo posee, cada una medida sobre su propia serie.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="El bloque ¿Me están pagando por este riesgo? del Panel: una tabla con la cartera, el benchmark y cada posición, con las columnas peso, volatilidad, rentabilidad anual, Sortino, Sharpe, beta y correlación, y debajo el gráfico riesgo/rentabilidad con la línea discontinua que pasa por el rombo del benchmark" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "El mismo número no es la misma afirmación"

    Un ratio no significa nada separado de la ventana y la clase de activo sobre la que se midió. Un tramo corto y favorable produce valores que un ciclo de mercado completo no sostendría, y las clases de activo con distintos ritmos de rentabilidad ocupan, por construcción, partes distintas de la escala.

    Dos ratios son comparables solo cuando cubren el mismo período y se anualizaron con el mismo factor observado — véase [Anualización observada](observed-annualization.md). La tabla dice qué *es* el número, no si el resultado fue bueno: ese juicio requiere el objetivo para el que se construyó la cartera.

!!! example "Ejemplo numérico"

    Rentabilidad de la cartera: 12%, tasa libre de riesgo: 3%, volatilidad: 15%

    $$S = \frac{0.12 - 0.03}{0.15} = 0.60$$

    Por cada 1% de volatilidad, la cartera ganó un 0.60% de rentabilidad excedente.

---

## ⚙️ Anualización {: #annualization }

Un ratio de Sharpe calculado sobre rentabilidades por período se escala a una cifra anual mediante la raíz cuadrada del número de períodos que contiene un año:

$$
S_{annual} = S_{period} \times \sqrt{f}
$$

El factor $f$ se **mide a partir de los datos observados** — el número de rentabilidades realmente utilizadas, reescalado a un año calendario completo durante el intervalo que cubren:

$$
f = \frac{N \times 365}{D}
$$

donde $N$ es el número de rentabilidades por período y $D$ los días calendario que abarcan. La raíz cuadrada proviene de que la varianza se suma entre períodos independientes, por lo que el escalado supone que las rentabilidades son IID (independientes e idénticamente distribuidas) — una aproximación que deja de ser válida para rentabilidades autocorrelacionadas.

!!! info "√252 es un resultado, no una constante"

    Una acción con precio diario aporta aproximadamente 252 rentabilidades a lo largo de un año calendario completo, por lo que $f \approx 252$ y el conocido $\sqrt{252}$ se recupera como resultado de la medición, en lugar de estar escrito en ella. Un instrumento con precio cada día calendario da $f \approx 365$ en su lugar, y un fondo con precio semanal, $f \approx 52$.

    → Véase **[Anualización observada](observed-annualization.md)** para la derivación y ejemplos resueltos.

---

## 🎛️ Equivalente en procesamiento de señales — Un momentum normalizado por su propio ruido {: #signal-processing-equivalent }

La señal del gráfico **Ratio de Sharpe móvil** es el cociente de dos ventanas rectangulares de $w$ observaciones (90 por defecto)
sobre las mismas rentabilidades excedentes:

$$
S_t^{(w)} = \frac{\text{MA}_w(R - r_{period})_t}{\sigma_t^{(w)}} \times \sqrt{f}
$$

- **El numerador es un momentum.** Para rentabilidades pequeñas $\sum R \approx \ln(P_t / P_{t-w})$, así que la media en ventana es
  cercana a una [tasa de cambio (ROC)](../indicators/roc.md) sobre $w$ observaciones, dividida por $w$: un filtro en peine sobre el logaritmo
  del precio, que responde a su tendencia y anula todo ciclo cuyo período divide a $w$.
- **El denominador es un control automático de ganancia.** Dividir por la [volatilidad móvil](volatility.md#signal-processing-equivalent)
  lleva el momentum al nivel de ruido de la misma ventana, como hace el [NATR](../indicators/natr.md) con los rangos.

La línea se lee así como una relación señal-ruido: cuánto del movimiento de la ventana fue deriva y cuánto ruido. Una
ventana cuyas rentabilidades son todas iguales no tiene ruido por el que dividir, y la línea no tiene valor ahí.

---

## ⚠️ Limitaciones {: #limitations }

### 📊 Penalización simétrica {: #symmetric-penalty }

El ratio de Sharpe penaliza la **volatilidad al alza** tanto como la volatilidad a la baja. Un activo que con frecuencia presenta picos al alza (¡algo muy deseable!) tendrá un ratio de Sharpe más bajo que otro con la misma rentabilidad y un menor movimiento al alza.

→ Para distribuciones de rentabilidad asimétricas, es preferible el **[Ratio de Sortino](sortino-ratio.md)**.

### 📈 Sensibilidad a los valores atípicos {: #sensitivity-to-outliers }

Unas pocas rentabilidades extremas pueden distorsionar significativamente la desviación estándar, lo que hace que el ratio de Sharpe sea inestable para períodos de tiempo cortos.

### 🔄 Dependencia del período temporal {: #time-period-dependency }

El ratio de Sharpe puede variar drásticamente según la ventana de retrospectiva. Una estrategia con un ratio de Sharpe excelente a 5 años puede tener un ratio de Sharpe pobre a 1 año (o viceversa).

---

## 🔗 Relacionado {: #related }

- 📊 **[Ratio de Sortino](sortino-ratio.md)** — Variante que solo considera la desviación a la baja
- ➗ **[Ganancias frente a pérdidas (Omega)](omega-ratio.md)** — Ganancias por encima de la misma tasa frente a déficits por debajo de ella
- 📊 **[Volatilidad](volatility.md)** — El denominador del ratio de Sharpe
- 📈 **[Rentabilidades](../../fundamentals/returns.md)** — El numerador del ratio de Sharpe
