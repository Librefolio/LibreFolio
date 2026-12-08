# 📉 Valor en riesgo

El valor en riesgo responde a una pregunta deliberadamente estrecha: en un horizonte dado y a un nivel de confianza elegido, ¿cuál es la pérdida que no debería superarse?

Lo estrecho es lo importante, y también es la trampa. El VaR marca **dónde comienza la cola** — es un umbral, no un máximo, y no dice nada sobre lo que queda más allá.

---

## 🔢 Fórmula {: #formula }

A un nivel de confianza $c$, el valor en riesgo es el cuantil de la distribución de pérdidas:

$$
VaR_c = \inf\left\{\, \ell : P(L \le \ell) \ge c \,\right\}
$$

En la práctica se trata de un ejercicio de ordenación: las pérdidas observadas en la ventana analizada se ordenan y la cifra se lee en la posición que indica el nivel de confianza.

El resultado es una **afirmación de frecuencia**. Al 95%, dice que en 19 de cada 20 periodos la pérdida no es peor que la cifra reportada — y que en el restante sí es peor, en una cuantía que esta medida no indica.

---

## 📜 Medido, no modelado {: #measured-not-modelled }

El valor en riesgo de LibreFolio es **histórico**: es el cuantil empírico de las pérdidas que la cartera experimentó realmente. No hay ninguna distribución asumida en él.

Esa es una elección deliberada frente a la alternativa más común, en la que se asume que los rendimientos se distribuyen normalmente y el cuantil se lee de esa curva.

!!! warning "El supuesto gaussiano falla exactamente cuando la cifra importa"

    Los rendimientos reales del mercado tienen **colas más gruesas** que una distribución normal: los movimientos extremos ocurren con más frecuencia, y son mayores, de lo que permite la curva de campana. Un VaR gaussiano paramétrico, por tanto, promete que los peores días son más raros de lo que son — y hace esa promesa con mayor confianza en los niveles de confianza altos, que son precisamente los que se usan para pensar en crisis.

    Es una medida de riesgo que resulta tranquilizadora en proporción a lo equivocada que está. El enfoque empírico no puede cometer ese error, porque nunca afirma una forma: cuenta lo que ocurrió.

La ventaja se gana, no es gratuita, y el precio está en la misma página que el beneficio:

!!! warning "No puede mostrarte una pérdida que nunca has vivido"

    Un cuantil empírico está acotado por la muestra de la que se extrae. Un historial corto, o uno tranquilo, produce un valor en riesgo tranquilo — no porque la cartera sea segura, sino porque todavía no se ha observado nada peor. La medida describe la ventana que se le dio, y una ventana que no contiene ninguna crisis no contiene pérdidas del tamaño de una crisis.

---

## 💡 Interpretación {: #interpretation }

Lee la cifra como *con qué frecuencia*, nunca como *cuánto en el peor caso*:

- **Es un umbral, no una cota.** Las pérdidas más allá de él no quedan excluidas — por construcción, se espera que ocurran a la tasa indicada.
- **No dice nada sobre la profundidad más allá.** Dos carteras pueden reportar el mismo VaR mientras una lo supera moderadamente y la otra catastróficamente. Esa diferencia es para lo que sirve el [VaR condicional](conditional-value-at-risk.md), y es la razón por la que esta sección comienza con esa cifra en lugar de esta.
- **Es una tasa, no un calendario.** «Un periodo de cada veinte» no significa un periodo malo cada veinte. Los periodos malos llegan en racimos, y un cuantil no tiene memoria del orden.

Esa última propiedad merece enunciarse con precisión, porque separa esta medida de la mitad de la sección: **si se baraja el orden de los rendimientos observados, el valor en riesgo no se mueve en absoluto.** Lee la distribución, no la secuencia. Las cifras que leen la secuencia — [Caída máxima](max-drawdown.md) y [Caída actual](current-drawdown.md) — pueden cambiar por completo con el mismo barajado. Ninguna de las dos visiones es completa por sí sola, y por eso se publican ambas.

La observación individual menos favorable de la ventana se reporta como cifra propia, [Peor realización](worst-realization.md): donde el valor en riesgo dice *uno de cada veinte periodos va peor que esto*, aquella dice *y lo peor fue esto, en esta fecha*.

---

## 🔄 Qué cambia aquí con la corrección del estimador de cola {: #what-the-correction-changes }

El promedio de la cola que usa el [VaR condicional](conditional-value-at-risk.md) se ha corregido, y la pregunta natural es si la cifra del valor en riesgo se mueve con él.

Lo hace en algunas configuraciones y en otras no, y la frontera entre ambas es exacta. De qué lado cae una cifra dada lo decide la aritmética, no la inspección, así que puede comprobarse en lugar de suponerse.

!!! info "La condición, completa"

    El valor en riesgo reportado cambia **exactamente cuando $(1-c) \cdot T$ es un número entero**, donde $c$ es el nivel de confianza y $T$ es el número de observaciones que entran en el cálculo de la cola.

    Cuando ese producto no es un número entero, ambas convenciones seleccionan la misma observación y la cifra no es meramente parecida sino idéntica.

### 🎚️ Por qué el cambio es todo o nada {: #why-the-change-is-all-or-nothing }

Un estudio de medición sobre 24 combinaciones de nivel de confianza y longitud de historial, 300 muestras cada una — 7.200 ensayos — encontró que todas las combinaciones eran de un tipo en el que **o bien todas las muestras se movían o ninguna lo hacía**. Ninguna combinación produjo una proporción intermedia.

Eso se desprende de lo que es la cifra. El valor en riesgo aquí es un **estadístico de orden**: el cálculo ordena las pérdidas observadas y lee la que está en la posición que indica el nivel de confianza, así que el número reportado es siempre una pérdida que la cartera experimentó realmente. Es una función escalonada de un índice, no una función continua de los datos.

Cuando se cumple la condición anterior, el índice se desplaza una posición — y un índice que se desplaza no se desplaza un poco. Selecciona una **observación distinta**. La cifra, por tanto, salta un estadístico de orden completo, y el mayor salto de ese tipo medido fue **+4,587%**. Entre números enteros, las dos convenciones redondean al mismo índice y la salida es idéntica bit a bit.

!!! info "Cuando la cifra se mueve, se mueve hacia arriba"

    Esta cifra y el [VaR condicional](conditional-value-at-risk.md) se mueven ambos en la misma dirección: hacia arriba. No se encontró ninguna configuración en la que alguno de los dos números se moviera hacia una lectura más optimista. Cuando un valor en riesgo cambió, el riesgo reportado previamente era **demasiado bajo**.

### 📅 Qué historiales se ven afectados {: #which-histories-are-affected }

$(1-c) \cdot T$ es un número entero cuando $T$ es divisible por 10 al 90% de confianza, por 20 al 95% y por 100 al 99%:

| Observaciones $T$ | 90% | 95% | 99% |
|---|---|---|---|
| 250 | se mueve | — | — |
| 500 | se mueve | se mueve | se mueve |
| 750 | se mueve | — | — |
| 1.000 | se mueve | se mueve | se mueve |
| 1.003 | — | — | — |
| 2.000 | se mueve | se mueve | se mueve |

El patrón de esa tabla merece nombrarse, porque es lo contrario de un caso límite raro: **los historiales afectados son los redondos**. Un año, dos años, tres años, mil días — los números redondos son precisamente los divisibles, y los números redondos son lo que una interfaz te invita a escribir. Un historial de 1.003 observaciones, en cambio, no se ve afectado en ningún nivel de confianza.

Este es el hecho que responde a la pregunta que la corrección suele provocar — **por qué un análisis cambió y el de un colega no**. Dos análisis de la misma cartera con el mismo nivel de confianza pueden discrepar sobre si ocurrió algo, porque uno se ejecutó sobre una ventana redonda y el otro no. Ninguno está equivocado, y la diferencia entre ellos no es cuestión de grado: es la divisibilidad de un único entero.

### ⏳ El recuento de observaciones no es la longitud del historial {: #the-observation-count-is-not-the-history-length }

$T$ no es el número de días de la ventana. La cola se calcula a partir de rendimientos **compuestos por horizonte** — cada tramo de $n$ rendimientos consecutivos compuesto en uno solo — así que el número de valores que entran en el cálculo es

$$
T = N - n + 1
$$

donde $N$ es el número de rendimientos de la ventana y $n$ es el horizonte contado en observaciones. El parámetro **Horizonte (días)** $h$ está en **días naturales**, y se convierte en observaciones a la frecuencia con la que la serie se observó realmente — su [factor de anualización observado](observed-annualization.md) $f$:

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un horizonte abarca, por tanto, el mismo tramo de calendario en cada serie, hasta la observación más cercana. Treinta días — la tarjeta Treinta días malos que la app muestra junto a la del día malo — son $n = 21$ observaciones de una serie cotizada en días hábiles ($f \approx 252$) y $n = 30$ de una cotizada cada día natural ($f = 365$).

El análisis calcula exactamente estas cantidades y publica ambas junto con el resultado: $n$ como su horizonte en observaciones, $T$ como su recuento de observaciones. Ese recuento publicado, no la longitud de la ventana, es el $T$ al que se aplica la regla. Es también el recuento contra el que se comprueba el mínimo de 20 observaciones: con menos de 20 ventanas compuestas la cifra no se calcula, y el resultado vuelve como no disponible por historial insuficiente. Un mes malo necesita por tanto $N \ge 40$ rendimientos con $f \approx 252$, donde $n = 21$, y $N \ge 49$ con $f = 365$.

El horizonte es un campo de formulario del análisis, que por defecto es $h = 1$ y acepta valores de 1 a 365. Con el valor por defecto, $n = 1$ en todas las series — ninguna se observa más de una vez por día natural, así que $f \le 365$ — y $T = N$, que es por lo que los historiales redondos son los afectados.

Si se aumenta, la tabla anterior se invierte. Con $h = 10$, una serie cotizada en días hábiles compone $n = 7$ observaciones, así que un $N$ redondo da $T = N - 6$, un número que termina en 4; una serie cotizada cada día natural compone $n = 10$, y $T = N - 9$ termina en 1. Ninguno de los dos es divisible por 10, 20 o 100 en ningún caso, y lo mismo vale para cualquier serie observada al menos 54,75 veces al año ($f \ge 54{,}75$): diez días contienen entonces entre 2 y 10 observaciones, así que un $N$ redondo pierde entre 1 y 9 de ellas. En las mismas longitudes de historial, con $h = 10$ **250, 500, 750, 1.000, 1.250 y 2.000 observaciones no se ven afectadas en ninguno de los tres niveles de confianza**, en cualquiera de los dos tipos de serie. El horizonte por defecto de 1 es precisamente el ajuste bajo el cual se mueven los historiales redondos; un horizonte de 10 deja esos mismos historiales intactos — salvo en una serie observada con menos frecuencia, como un fondo semanal ($f \approx 52$), donde diez días siguen redondeando a una sola observación y $T = N$. Esto es una consecuencia de la aritmética y no un defecto de ella, pero sí significa que una comparación entre dos análisis tiene que coincidir en el horizonte, además de en la ventana y en el nivel — y, como el mismo horizonte contiene un $n$ distinto con un $f$ distinto, también en la frecuencia observada de la serie.

!!! info "Cómo comprobar un caso concreto"

    Toma el recuento de observaciones que el valor en riesgo publica con sus cifras — `observations`, ya ajustado por el horizonte y publicado junto a `horizon_observations` — y multiplícalo por $1 - c$. Un número entero significa que la cifra se desplazó una observación; cualquier otra cosa significa que no cambió. El recuento de observaciones en los metadatos del resultado (`n_observations`, véase [Calidad de datos](data-quality.md)) es $N$, contado antes de la composición: solo es igual a $T$ cuando $n = 1$.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Silenciosa más allá del umbral"

    La medida se detiene en la frontera de la cola. Si las pérdidas más allá son algo peores o muchas veces peores es información que no proporciona, y ningún nivel de confianza la recupera. Usa el [VaR condicional](conditional-value-at-risk.md) para la profundidad.

!!! warning "El nivel de confianza cambia la pregunta, no la precisión"

    Pasar del 95% al 99% no produce una respuesta más precisa; pregunta por un evento más raro. También pregunta por uno estimado a partir de menos observaciones, así que el nivel más alto se lee de una porción más fina del mismo historial.

!!! warning "Un horizonte largo cuenta ventanas superpuestas, no independientes"

    Por encima de un día, la cola se lee de ventanas **superpuestas**: `horizon_compounded_returns` compone cada tramo de $n$ rendimientos consecutivos, empezando una observación después del tramo anterior, así que dos ventanas vecinas comparten $n - 1$ de sus $n$ rendimientos. El recuento $T = N - n + 1$ sobrestima, por tanto, cuánta evidencia independiente respalda la cifra.

    El valor en riesgo a 30 días — la tarjeta Treinta días malos, `historical_var` y `asset_set_var` con un horizonte de 30 días — ilustra la brecha. Un año de una serie cotizada en días hábiles da $N \approx 252$ rendimientos y $n = 21$, de donde $T = 232$ ventanas; pero esas ventanas contienen solo unos $252 / 21 = 12$ meses **no superpuestos**. La cola del 5% de $T = 232$ son unas 12 ventanas, y las ventanas que comparten 20 de sus 21 días describen en su mayoría uno o dos tramos malos vistos desde días de inicio adyacentes. El umbral de 20 ventanas compuestas se alcanza a partir de $N = 40$ rendimientos, que son menos de dos meses independientes.

    La cifra de 1 día no tiene tal superposición: cada una de sus $T = N$ observaciones es un día separado. En la misma ventana y nivel de confianza, el valor en riesgo a 30 días es por tanto una **estimación mucho más ruidosa** que la de 1 día — otra ventana, o un único mes de crisis adicional, puede moverla mucho más — y debe leerse como un orden de magnitud, no hasta su último dígito.

!!! warning "Hereda su ventana"

    La cifra se calcula a partir de los rendimientos del periodo analizado, sobre el calendario de observaciones que esas series comparten. La ventana, el recuento de observaciones y la base utilizada se publican con el resultado — véase [Calidad de datos](data-quality.md).

---

## 🔗 Relacionado {: #related }

- 🌊 **[VaR condicional](conditional-value-at-risk.md)** — hasta dónde llega la cola una vez superado el umbral
- 📉 **[Caída máxima](max-drawdown.md)** — la peor caída a lo largo del camino, que un cuantil no puede ver
- 📊 **[Volatilidad](volatility.md)** — la dispersión en su conjunto, en lugar de un punto de la distribución
- ⏮️ **[Repetición histórica](historical-replay.md)** — un episodio concreto en lugar de un estadístico resumen
- 🔻 **[Peor realización](worst-realization.md)** — la observación individual más profunda, como un hecho fechado en lugar de una tasa
- 🧪 **[Calidad de datos](data-quality.md)** — la ventana y las observaciones de las que se leyó el cuantil
