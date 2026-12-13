# 📉 Caída máxima

La caída máxima (MDD) mide **el mayor descenso de pico a valle** de la curva de rendimientos compuestos antes de que se establezca un nuevo pico. Responde a la pregunta: *"¿Cuál fue la peor caída que atravesó una inversión, desde un máximo hasta el mínimo posterior?"*

La curva se construye a partir de los **rendimientos**, no del dinero mantenido. Un depósito eleva el valor de una cartera sin ser una recuperación, y un retiro lo reduce sin ser una caída; una curva de valores registraría ambos como movimientos de mercado. Una curva de rendimientos compuestos no registra ninguno de los dos.

---

## 🔢 Fórmula {: #formula }

Los rendimientos $r_1, \dots, r_T$ del período se componen en un índice de crecimiento que parte de $1$ el día anterior al primer rendimiento:

$$
W_0 = 1, \qquad W_t = \prod_{s=1}^{t} (1 + r_s)
$$

La caída en cualquier punto $t$ es la distancia de ese índice respecto del nivel más alto que había alcanzado hasta ese momento:

$$
DD_t = \frac{W_t - \max_{\tau \leq t} W_\tau}{\max_{\tau \leq t} W_\tau}
$$

y la caída máxima es el valor mínimo (el más negativo) de $DD_t$ en todo el período de observación:

$$
MDD = \frac{Trough - Peak}{Peak} = \min_{t} DD_t
$$

!!! info "Qué rendimientos compone la curva"

    Los rendimientos son los de la serie que preparó el análisis (`wealth_index` y `underwater_drawdown`, leídos por `summarize_drawdown` y `drawdown_episodes`):

    - en una **cartera** o un **bróker**, el [rendimiento ponderado por tiempo](../performance-metrics/portfolio-engine/twrr.md) (TWRR) de cada día, que es neutro a los depósitos y retiros por construcción;
    - en un **activo**, sus rendimientos de precio, convertidos a la moneda del análisis;
    - en una cartera restringida a algunos de sus activos, o en el modo que mide la composición de hoy, los pesos de hoy replicados sobre los rendimientos pasados de los activos — un backtest de las posiciones actuales, que el resultado declara en su `return_basis` (`current_composition_backtest`).

    La [caída actual](current-drawdown.md), el [índice de Ulcer](ulcer-index.md) y los cuantiles de caída recorren la misma curva.

---

## 💡 Interpretación {: #interpretation }

| Caída máxima | Contexto típico |
|---|---|
| $-5\%$ a $-10\%$ | Corrección normal, cartera bien diversificada |
| $-10\%$ a $-20\%$ | Corrección significativa |
| $-20\%$ a $-30\%$ | Territorio de mercado bajista |
| $-30\%$ a $-50\%$ | Mercado bajista severo (2008, COVID-2020) |
| $> -50\%$ | Catastrófico (posiciones concentradas, cripto) |

!!! example "Ejemplo numérico"

    Índice de crecimiento, reajustado a 100: 100 → 120 → 90 → 110 → 130 (rendimientos de $+20\%$, $-25\%$, $+22.2\%$, $+18.2\%$)

    - Pico: 120
    - Valle: 90
    - MDD: $(90 - 120) / 120 = -25\%$
    - Recuperación: volvió a alcanzar 120 y luego alcanzó un nuevo máximo en 130

    Si el inversor hubiera depositado dinero el día del valle, el valor de la cartera habría dado un salto mientras que el índice de arriba no se habría movido: el depósito es capital añadido, no terreno recuperado.

---

## ⏱️ Tiempo de recuperación {: #recovery-time }

Una medida igualmente importante es el **tiempo de recuperación** — cuánto tiempo permaneció la cartera por debajo de un pico que ya había alcanzado. El reloj arranca en el **pico**, no en el valle: comienza el día en que la cartera abandona su marca de máximo histórico y se detiene solo cuando esa marca se alcanza de nuevo.

$$
T_{recovery} = t_{recovery} - t_{peak}
$$

El descenso forma parte, por tanto, de la cuenta, y la duración se expresa en **días naturales** entre esas dos fechas. El peor episodio siempre se informa junto con su estado, y el estado decide qué más se puede decir de él:

| Estado de recuperación | Qué significa | Qué lo acompaña |
|---|---|---|
| *recuperado* | Se volvió a alcanzar el pico anterior | Fechas de pico, valle y recuperación; la duración es definitiva |
| *abierto* | No se volvió a alcanzar el pico dentro del período observado | Fechas de pico y valle, y **ninguna fecha de recuperación**; la duración sigue en curso |
| *sin caída* | La cartera nunca cerró por debajo de un pico anterior | Sin fechas y sin fracción recuperada; la profundidad y la duración son cero |

No son convenciones de presentación: las combinaciones se imponen sobre el propio resultado, de modo que un episodio abierto no puede llevar una fecha de recuperación, y un episodio que nunca ocurrió no puede llevar una recuperación parcial.

!!! info "Cuando la caída sigue abierta"

    Si no se ha vuelto a alcanzar el pico al final del período observado, no hay fecha de recuperación, y la duración se mide hasta la última observación:

    $$
    T_{open} = t_{last} - t_{peak}
    $$

    Esta cifra **crece con cada día que pasa** mientras la cartera permanezca por debajo del pico: la cifra no está variando por error; el episodio simplemente aún no ha terminado.

    Un episodio abierto también tiene una **fracción recuperada** entre $0$ y $1$: cuánto de la caída, medida desde el valle, se ha remontado ya. Es una lectura de progreso más que un veredicto — la parte del descenso que se ha deshecho hasta ahora — y es la cifra que responde a la pregunta que realmente se hace un inversor que sigue bajo el pico.

!!! warning "Por qué la cuenta empieza en el pico"

    Medir solo el ascenso de vuelta — del valle a un nuevo pico — arroja siempre un número **menor**, porque descarta el descenso en sí. Pero el inversor ya estaba por debajo de la marca de máximo histórico mientras la cartera caía: ese tramo no es un preludio de la pérdida, es la pérdida en curso. Empezar la cuenta en el pico informa de todo el período pasado bajo el pico, que es el período que el inversor realmente tuvo que vivir.

Contexto histórico, por clase de activo:

| Clase de activo | Tiempo de recuperación típico (tras una caída importante) |
|-------------|---------------------------------------------|
| Acciones de EE. UU. (S&P 500) | 1-5 años |
| Bonos | De meses a 1-2 años |
| Cripto | Muy variable (de meses a años) |

Estas cifras son historia general del mercado, no una medición de LibreFolio, y no se indica la base sobre la que se contaron — los tiempos de recuperación publicados a veces se miden desde el valle y a veces desde el pico. Por lo tanto, **no son directamente comparables** con la duración indicada arriba, que siempre cuenta desde el pico y cubre, por ello, un tramo más largo que una cifra basada en el valle para el mismo episodio.

!!! warning "Asimetría de las pérdidas"

    Una pérdida del 50% requiere una **ganancia del 100%** para recuperarse:

    $$
    \text{Ganancia requerida} = \frac{1}{1 + MDD} - 1 = \frac{-MDD}{1 + MDD}
    $$

    <div style="display: flex; justify-content: center;">

    | Pérdida | Ganancia requerida |
    |:----:|:-------------:|
    | -10% | +11.1% |
    | -25% | +33.3% |
    | -50% | +100% |
    | -75% | +300% |

    </div>

    Una pérdida total no tiene una ganancia de recuperación finita: en $MDD = -100\%$ el denominador $1 + MDD$ es cero, y ninguna ganancia devuelve un valor que se ha ido a nada.

La tabla anterior es la aritmética general de la asimetría, tabulada frente a la profundidad de la caída **máxima**, y el resultado de la caída incluye esa cifra para la peor caída en sí. Junto a su profundidad publica la **ganancia de valle a pico**, $-MDD / (1 + MDD)$: la ganancia necesaria para remontar desde el peor valle hasta el pico anterior — $+33.3\%$ desde 90 hasta 120 en el ejemplo anterior. La cifra se ofrece tanto para un episodio abierto como para uno recuperado, porque describe cuán profunda fue la caída, no si se ha vuelto a subir. Es cero cuando no hubo caída; una pérdida total la deja sin número, y el resultado incluye una advertencia que explica por qué.

La misma fórmula, calculada por una única función compartida por ambas cifras, se aplica también a la caída **actual**: allí indica cuánta ganancia se necesita para volver al pico *desde donde está hoy la cartera*, que es la única versión de la pregunta sobre la que todavía se puede actuar. Ambas lecturas coinciden solo cuando la cartera resulta estar en su punto más profundo de toda su historia — véase [caída actual](current-drawdown.md#what-it-takes-to-get-back).

---

## 📊 Gráfico de caídas {: #drawdown-chart }

Un gráfico de caídas representa $DD_t$ a lo largo del tiempo. Siempre es cero o negativo, y toca cero en cada nuevo pico. El valle más profundo es la caída máxima. Esta visualización facilita:

- Identificar el **momento** de los períodos de peor caso
- Ver con qué frecuencia se producen las caídas
- Comparar los patrones de recuperación entre distintas estrategias

En el gráfico del activo, esta es la señal **Caída desde el máximo**. Visto como un filtro, divide la serie por un detector de picos con retención — véase [Caída actual](current-drawdown.md#signal-processing-equivalent).

---

## 🔗 Relacionado {: #related }

- 📊 **[Volatilidad](volatility.md)** — La desviación estándar no capta la severidad de la caída
- 📐 **[Ratio de Sharpe](sharpe-ratio.md)** — Rentabilidad ajustada al riesgo (usa la volatilidad, no la caída)
- 🔀 **[Diversificación](../../portfolio-theory/diversification.md)** — La herramienta principal para reducir la caída máxima
