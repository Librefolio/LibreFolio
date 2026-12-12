# 📊 Ratio de Sortino

El ratio de Sortino es una variante del ratio de Sharpe en la que solo se penaliza la **volatilidad a la baja**. Reconoce que a los inversores les preocupan principalmente las pérdidas, no las sorpresas al alza.

---

## 🔢 Fórmula {: #formula }

$$
So = \frac{R_p - R_f}{\sigma_d}
$$

donde:

- $R_p$ = rendimiento de la cartera (anualizado)
- $R_f$ = tasa libre de riesgo (o rendimiento mínimo aceptable)
- $\sigma_d$ = **desviación a la baja** (anualizada)

En LibreFolio el umbral es la **tasa libre de riesgo** del lector: la única tasa anual fija establecida en el campo de la tasa de cada página de riesgo (bajo la línea del período en la pestaña Riesgo de un activo individual, junto a **Comparar con** en las demás), 0% hasta que se establezca, y el mismo valor que el $R_f$ del ratio de Sharpe y que el umbral de [Ganancias frente a Pérdidas (Omega)](omega-ratio.md) y de la semidesviación. Qué tasa elegir, y por qué una letra a corto plazo en lugar de un bono a largo plazo, se explica en [La tasa libre de riesgo](sharpe-ratio.md#risk-free-rate).

!!! info "Cómo interviene el umbral en el cálculo"

    El umbral —el rendimiento mínimo aceptable— se proporciona como una tasa **anual efectiva** y se convierte en una tasa **efectiva por período** mediante la misma conversión que utiliza el ratio de Sharpe:

    $$
    r_{period} = (1 + r_{annual})^{1/f} - 1
    $$

    donde $f$ es el mismo factor de anualización que escala la desviación a la baja, medido a partir de los datos observados — véase [Anualización observada](observed-annualization.md). Ese umbral por período se resta entonces de cada rendimiento del período, tanto en los rendimientos excedentes como dentro de la desviación a la baja que se muestra a continuación, de modo que una única definición de «aceptable» rige por igual el numerador y el denominador.

### 📐 Desviación a la baja {: #downside-deviation }

$$
\sigma_d = \sqrt{\frac{1}{N} \sum_{i=1}^{N} \min(R_i - R_f, 0)^2}
$$

Solo los rendimientos **por debajo** del umbral contribuyen a la desviación a la baja. Los rendimientos por encima del umbral contribuyen con cero.

---

## ⚖️ Dos convenciones de desviación a la baja {: #two-downside-conventions }

Dos cantidades diferentes se denominan comúnmente «desviación a la baja», y difieren en dos aspectos: uno insignificante y otro decisivo.

| | Punto de referencia | Divisor |
|---|---|---|
| **Convención del umbral** (usada aquí) | Un umbral **elegido** — el rendimiento mínimo aceptable | $N$, todas las observaciones |
| **Convención de la media** | La **media muestral de la propia serie** | $N - 1$, las observaciones menos una |

**La diferencia en el divisor es insignificante.** Cuando el umbral coincide por casualidad con la media muestral, los dos resultados difieren solo por el factor $\sqrt{N/(N-1)}$ — a lo largo de un año de observaciones diarias, aproximadamente dos partes entre mil. Es una elección contable, no un cambio de significado.

**El punto de referencia es el decisivo**, y la brecha que abre no tiene límite superior. Los siguientes valores se derivan directamente de las dos definiciones aplicadas a series construidas — son cálculos que un lector puede reproducir, no el resultado de una ejecución de LibreFolio:

| Serie de 250 observaciones | Convención de la media | Convención del umbral (umbral $= 0$) |
|---|---|---|
| **Pierde exactamente 0.5% cada día** | **0.000000** | **0.005000** |
| Alterna $+1\%$ y $-1\%$ alrededor de cero | 0.007085 | 0.007071 |
| Gana exactamente 0.5% cada día | 0.000000 | 0.000000 |

La primera fila es todo el argumento. Una cartera que pierde medio punto porcentual **todos los días durante un año** nunca se desvía de su propia media, porque su media *es* esa pérdida diaria — así que la convención de la media mide su riesgo a la baja como exactamente cero. La convención del umbral, si se le pregunta cuánto cayó la serie por debajo de cero, responde que cayó por debajo en cada uno de los 250 días.

!!! warning "No son dos estimaciones de la misma cantidad"

    Las dos convenciones responden a preguntas diferentes. Medir contra la media de la propia serie pregunta *cuán inconsistente soy con mi propio historial*; medir contra un umbral elegido pregunta *cuánto caigo por debajo de lo que pedí*. Solo la segunda puede informar de que perder de forma constante es un riesgo — la primera, por construcción, no puede ver una pérdida que nunca varía.

    Ninguna es incorrecta en general. La convención de la media pertenece naturalmente a la optimización de carteras, donde la cantidad que se minimiza es la dispersión en torno a la media que alcance la asignación. La cuestión de la que trata esta página es la otra: el umbral es algo que el inversor declara de antemano, y el ratio informa del resultado frente a él.

LibreFolio utiliza la **convención del umbral con el divisor $N$** — la fórmula dada arriba. El umbral es un parámetro explícito del análisis y es cero a menos que se establezca en otro valor, así que, por defecto, la pregunta planteada es *cuánto cayó la cartera por debajo del punto de equilibrio y si su resultado estuvo por encima de él*.

---

## 💡 Interpretación {: #interpretation }

| Ratio de Sortino | Qué significa el valor |
|---|---|
| $< 0$ | El rendimiento quedó por debajo del umbral: el numerador es negativo sea cual sea la desviación a la baja que resulte |
| $0 - 1.0$ | Menos de una unidad de rendimiento excedente por unidad de desviación a la baja |
| $1.0 - 2.0$ | De una a dos unidades de rendimiento excedente por unidad de desviación a la baja |
| $> 2.0$ | Más de dos unidades de rendimiento excedente por unidad de desviación a la baja — poco común en períodos largos, y mucho más habitual en períodos cortos y favorables |

!!! warning "Lee la escala antes de leer el número"

    Estos rangos se expresan en unidades de desviación **a la baja**, por lo que un Sortino y un Sharpe con el mismo valor numérico no son la misma afirmación sobre una cartera. Y, como con cualquier ratio de esta familia, el valor depende de la ventana y de la clase de activo sobre la que se midió: un tramo corto y favorable y un ciclo de mercado completo no producen cifras comparables, ni siquiera para la misma cartera. La tabla dice qué *es* el número, no si es bueno.

!!! example "Ejemplo numérico"

    Rendimiento de la cartera: 12%, tasa libre de riesgo: 3%, desviación a la baja: 10%

    $$So = \frac{0.12 - 0.03}{0.10} = 0.90$$

    Compara con Sharpe (si la σ total = 15%): $S = 0.60$. El ratio de Sortino es mayor porque se excluye la volatilidad al alza.

---

## 📊 Sharpe frente a Sortino {: #sharpe-vs-sortino }

| Aspecto | Sharpe | Sortino |
|--------|--------|---------|
| **Medida de riesgo** | Desviación estándar total | Solo desviación a la baja |
| **¿Penaliza el alza?** | Sí ❌ | No ✅ |
| **Mejor para** | Distribuciones de rendimiento simétricas | Rendimientos asimétricos / sesgados |
| **Ejemplo** | Índice de mercado amplio | Estrategias con opciones, carteras concentradas |

### 🔑 Cuándo preferir Sortino {: #when-to-prefer-sortino }

- **Distribuciones sesgadas**: estrategias que tienen ganancias grandes ocasionales pero pérdidas controladas
- **Carteras basadas en opciones**: pagos inherentemente asimétricos
- **Acciones de crecimiento**: tienden a tener distribuciones de rendimiento con sesgo positivo
- **Cualquier inversor** que se preocupe más por el riesgo a la baja que por el riesgo total

---

## 🎛️ Equivalente en procesamiento de señales — Un detector RMS de media onda {: #signal-processing-equivalent }

La señal del gráfico **Semidesviación móvil** conserva solo la parte de cada rentabilidad situada por debajo del objetivo, la eleva al cuadrado, la
promedia sobre una ventana rectangular de $w$ observaciones (30 por defecto) y toma la raíz:

$$
d_t^{(w)} = \sqrt{\frac{1}{w}\sum_{i=t-w+1}^{t} \min(R_i - R_f,\ 0)^2}\ \times \sqrt{f}
$$

El $\min(\cdot, 0)$ es un **rectificador de media onda**: la mitad superior de la onda se corta antes de medir la potencia, de modo que una
subida no añade nada y una caída añade su cuadrado. El divisor es la ventana entera $w$, no el número de caídas — la
convención de [Dos convenciones de desviación a la baja](#two-downside-conventions) — así que una ventana sin una sola caída lee
cero, un valor definido.

Frente a la [volatilidad móvil](volatility.md#signal-processing-equivalent), que mide la energía de ambas mitades
alrededor de su media, la diferencia entre las dos líneas lee la asimetría de la ventana. Para rentabilidades repartidas por igual alrededor
del objetivo, la semidesviación vale aproximadamente $\sigma/\sqrt{2}$; muy por debajo de eso, la energía estaba en las subidas.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Sesgo de muestras pequeñas"

    La desviación a la baja requiere suficientes puntos de datos por debajo del umbral. Con pocos rendimientos negativos (por ejemplo, períodos cortos de mercado alcista), la estimación deja de ser fiable y el ratio de Sortino puede resultar engañosamente alto.

---

## 🔗 Relacionados {: #related }

- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — Variante de volatilidad total
- ➗ **[Ganancias frente a Pérdidas (Omega)](omega-ratio.md)** — El mismo numerador, sobre el déficit medio en lugar de la semidesviación
- 📊 **[Volatilidad](volatility.md)** — Comprender la desviación estándar
- 📈 **[Caída máxima](max-drawdown.md)** — Otra métrica centrada en las caídas
