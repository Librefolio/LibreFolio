# 🎯 Qué observación es el VaR {: #what-the-correction-changes }

El promedio de la cola que usa el [VaR condicional](../conditional-value-at-risk.md) se ha corregido, y la pregunta natural es si la cifra del valor en riesgo se mueve con él.

Lo hace en algunas configuraciones y en otras no, y la frontera entre ambas es exacta. De qué lado cae una cifra dada lo decide la aritmética, no la inspección, así que puede comprobarse en lugar de suponerse.

!!! info "La condición, completa"

    El valor en riesgo reportado cambia **exactamente cuando $(1-c) \cdot T$ es un número entero**, donde $c$ es el nivel de confianza y $T$ es el número de observaciones que entran en el cálculo de la cola.

    Cuando ese producto no es un número entero, ambas convenciones seleccionan la misma observación y la cifra no es meramente parecida sino idéntica.

---

## 🎚️ Por qué el cambio es todo o nada {: #why-the-change-is-all-or-nothing }

Un estudio de medición sobre 24 combinaciones de nivel de confianza y longitud de historial, 300 muestras cada una — 7.200 ensayos — encontró que todas las combinaciones eran de un tipo en el que **o bien todas las muestras se movían o ninguna lo hacía**. Ninguna combinación produjo una proporción intermedia.

Eso se desprende de lo que es la cifra. El valor en riesgo aquí es un **estadístico de orden**: el cálculo ordena las pérdidas observadas y lee la que está en la posición que indica el nivel de confianza, así que el número reportado es siempre una pérdida que la cartera experimentó realmente. Es una función escalonada de un índice, no una función continua de los datos.

Cuando se cumple la condición anterior, el índice se desplaza una posición — y un índice que se desplaza no se desplaza un poco. Selecciona una **observación distinta**. La cifra, por tanto, salta un estadístico de orden completo, y el mayor salto de ese tipo medido fue **+4,587%**. Entre números enteros, las dos convenciones redondean al mismo índice y la salida es idéntica bit a bit.

!!! info "Cuando la cifra se mueve, se mueve hacia arriba"

    Esta cifra y el [VaR condicional](../conditional-value-at-risk.md) se mueven ambos en la misma dirección: hacia arriba. No se encontró ninguna configuración en la que alguno de los dos números se moviera hacia una lectura más optimista. Cuando un valor en riesgo cambió, el riesgo reportado previamente era **demasiado bajo**.

---

## 📅 Qué historiales se ven afectados {: #which-histories-are-affected }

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

---

## ⏳ El recuento de observaciones no es la longitud del historial {: #the-observation-count-is-not-the-history-length }

$T$ no es el número de días de la ventana. La cola se calcula a partir de rendimientos **compuestos por horizonte** — cada tramo de $n$ rendimientos consecutivos compuesto en uno solo — así que el número de valores que entran en el cálculo es

$$
T = N - n + 1
$$

donde $N$ es el número de rendimientos de la ventana y $n$ es el horizonte contado en observaciones. El parámetro **Horizonte (días)** $h$ está en **días naturales**, y se convierte en observaciones a la frecuencia con la que la serie se observó realmente — su [factor de anualización observado](../observed-annualization.md) $f$:

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un horizonte abarca, por tanto, el mismo tramo de calendario en cada serie, hasta la observación más cercana. Treinta días — la tarjeta Treinta días malos que la app muestra junto a la del día malo — son $n = 21$ observaciones de una serie cotizada en días hábiles ($f \approx 252$) y $n = 30$ de una cotizada cada día natural ($f = 365$).

El análisis calcula exactamente estas cantidades y publica ambas junto con el resultado: $n$ como su horizonte en observaciones, $T$ como su recuento de observaciones. Ese recuento publicado, no la longitud de la ventana, es el $T$ al que se aplica la regla. Es también el recuento contra el que se comprueba el mínimo de 20 observaciones: con menos de 20 ventanas compuestas la cifra no se calcula, y el resultado vuelve como no disponible por historial insuficiente. Un mes malo necesita por tanto $N \ge 40$ rendimientos con $f \approx 252$, donde $n = 21$, y $N \ge 49$ con $f = 365$.

El horizonte es un campo de formulario del análisis, que por defecto es $h = 1$ y acepta valores de 1 a 365. Con el valor por defecto, $n = 1$ en todas las series — ninguna se observa más de una vez por día natural, así que $f \le 365$ — y $T = N$, que es por lo que los historiales redondos son los afectados.

Si se aumenta, la tabla anterior se invierte. Con $h = 10$, una serie cotizada en días hábiles compone $n = 7$ observaciones, así que un $N$ redondo da $T = N - 6$, un número que termina en 4; una serie cotizada cada día natural compone $n = 10$, y $T = N - 9$ termina en 1. Ninguno de los dos es divisible por 10, 20 o 100 en ningún caso, y lo mismo vale para cualquier serie observada al menos 54,75 veces al año ($f \ge 54{,}75$): diez días contienen entonces entre 2 y 10 observaciones, así que un $N$ redondo pierde entre 1 y 9 de ellas. En las mismas longitudes de historial, con $h = 10$ **250, 500, 750, 1.000, 1.250 y 2.000 observaciones no se ven afectadas en ninguno de los tres niveles de confianza**, en cualquiera de los dos tipos de serie. El horizonte por defecto de 1 es precisamente el ajuste bajo el cual se mueven los historiales redondos; un horizonte de 10 deja esos mismos historiales intactos — salvo en una serie observada con menos frecuencia, como un fondo semanal ($f \approx 52$), donde diez días siguen redondeando a una sola observación y $T = N$. Esto es una consecuencia de la aritmética y no un defecto de ella, pero sí significa que una comparación entre dos análisis tiene que coincidir en el horizonte, además de en la ventana y en el nivel — y, como el mismo horizonte contiene un $n$ distinto con un $f$ distinto, también en la frecuencia observada de la serie.

!!! info "Cómo comprobar un caso concreto"

    Toma el recuento de observaciones que el valor en riesgo publica con sus cifras — `observations`, ya ajustado por el horizonte y publicado junto a `horizon_observations` — y multiplícalo por $1 - c$. Un número entero significa que la cifra se desplazó una observación; cualquier otra cosa significa que no cambió. El recuento de observaciones en los metadatos del resultado (`n_observations`, véase [Calidad de datos](../data-quality/index.md)) es $N$, contado antes de la composición: solo es igual a $T$ cuando $n = 1$.
