# 🎯 Qué observación es el VaR {: #what-the-correction-changes }

El valor en riesgo aquí es un **estadístico de orden**: el cálculo ordena las pérdidas observadas, de la peor a la mejor, y toma la que ocupa la posición que indica el nivel de confianza. La cifra reportada es siempre una pérdida que la cartera experimentó realmente. Esta página indica cuál es esa posición y qué es el recuento $T$ que hay detrás.

---

## 🔢 La posición en la cola {: #the-position-in-the-tail }

Con $T$ pérdidas ordenadas de la peor a la mejor y un nivel de confianza $c$, la cola nominal contiene $m = (1-c) \cdot T$
observaciones, y el valor en riesgo es la $\lceil m \rceil$-ésima peor pérdida:

$$
VaR_c = L_{(\lceil m \rceil)}, \qquad m = (1 - c)\,T
$$

Las pérdidas tienen un límite inferior de cero: cuando la observación en esa posición es una ganancia, el valor en riesgo es cero, nunca
negativo.

!!! example "250 y 500 días al 95%"

    Con $T = 250$, $m = 12.5$: el valor en riesgo es la 13.ª peor pérdida. Con $T = 500$, $m = 25$ exacto: es la
    25.ª peor pérdida — la última observación dentro de la cola nominal.

---

## 🎚️ Una función escalonada del índice {: #why-the-change-is-all-or-nothing }

Como lee una sola posición, la cifra es una función escalonada de un índice, no una función continua de los datos.
Entre una posición y la siguiente no se mueve en absoluto; cuando la posición se desplaza, selecciona una **observación
distinta** y salta un estadístico de orden completo.

Así que dos formas de contar la cola o dan la cifra idéntica, bit a bit, o difieren en una observación completa.
Nada intermedio es posible.

---

## 📅 Cuándo $(1-c) \cdot T$ es un número entero {: #which-histories-are-affected }

Cuando $m$ no es un número entero, $\lceil m \rceil = \lfloor m \rfloor + 1$, y las dos formas habituales de contar la cola
eligen la misma observación. Cuando $m$ es entero, se separan: LibreFolio toma la $m$-ésima peor pérdida, la última dentro
de la cola; una convención que cuenta $\lfloor m \rfloor + 1$ toma la $(m+1)$-ésima, una convención menos severa.

$m$ es entero cuando $T$ es divisible por 10 al 90% de confianza, por 20 al 95% y por 100 al 99%:

| Observaciones $T$ | 90% | 95% | 99% |
|---|---|---|---|
| 250 | entero | — | — |
| 500 | entero | entero | entero |
| 750 | entero | — | — |
| 1000 | entero | entero | entero |
| 1003 | — | — | — |
| 2000 | entero | entero | entero |

**Los casos enteros son los historiales limpios.** Un año, dos años, mil días: los números redondos son los divisibles,
y los números redondos son los que una interfaz te invita a escribir. Un historial de 1.003 observaciones no es entero en
ningún nivel de confianza.

!!! tip "Comparar con otra herramienta"

    En un historial redondo, una cifra calculada en otro sitio puede quedar exactamente una observación por debajo de
    esta cifra, solo por este motivo. Iguala la longitud del historial y el nivel de confianza antes de interpretar la
    diferencia.

---

## ⏳ El recuento de observaciones no es la longitud del historial {: #the-observation-count-is-not-the-history-length }

$T$ no es el número de días de la ventana. La cola se calcula a partir de rentabilidades **compuestas al horizonte**
—cada bloque de $n$ rentabilidades consecutivas compuesto en una sola—, por lo que el número de valores que entran en el
cálculo es

$$
T = N - n + 1
$$

donde $N$ es el número de rentabilidades de la ventana y $n$ es el horizonte contado en observaciones. El
parámetro **Horizonte (días)** $h$ está en **días naturales**, convertido al ritmo al que se observó la serie — su
[factor de anualización observado](../observed-annualization.md) $f$:

$$
n = \max\left(1,\ \operatorname{round}\left(\frac{h \cdot f}{365}\right)\right)
$$

Un horizonte abarca, por tanto, el mismo tramo de calendario en todas las series, redondeando a la observación más próxima.

!!! example "Treinta días en dos tipos de series"

    Treinta días —la tarjeta Treinta días malos junto al día malo— son $n = 21$ observaciones de una serie cotizada en
    días hábiles ($f \approx 252$), y $n = 30$ de una cotizada todos los días naturales ($f = 365$).

El análisis publica ambas cantidades junto con el resultado: $n$ como su horizonte en observaciones y $T$ como su
recuento de observaciones. Ese recuento publicado, y no la longitud de la ventana, es el $T$ de la regla anterior.

También es el recuento con el que se compara el mínimo de 20 observaciones: con menos de 20 ventanas compuestas la cifra
no se calcula, y el resultado se devuelve como no disponible por historial insuficiente. Un mes malo necesita, por tanto,
$N \ge 40$ rentabilidades con $f \approx 252$, donde $n = 21$, y $N \ge 49$ con $f = 365$.

### 🔀 Cómo el horizonte desplaza los casos enteros {: #how-the-horizon-moves-the-whole-cases }

El horizonte es un campo de formulario del análisis, con valor predeterminado $h = 1$ y que acepta valores de 1 a 365. Con el valor
predeterminado, $n = 1$ en todas las series —ninguna se observa más de una vez por día natural, así que $f \le 365$— y $T = N$: los
historiales redondos son los enteros.

Súbelo y la tabla anterior se invierte:

- con $h = 10$, una serie cotizada en días hábiles compone $n = 7$ observaciones, así que un $N$ redondo da $T = N - 6$, un
  número que termina en 4;
- una serie cotizada todos los días naturales compone $n = 10$, y $T = N - 9$ termina en 1.

Ninguno de los dos es divisible por 10, 20 o 100. Lo mismo vale para cualquier serie observada al menos 54,75 veces al año: diez días
contienen entonces entre 2 y 10 observaciones, así que un $N$ redondo pierde entre 1 y 9 de ellas.

Con $h = 10$, 250, 500, 750, 1000, 1250 y 2000 observaciones no son enteras en ninguno de los tres niveles de confianza, en
ninguno de los dos tipos de serie.

La excepción es una serie observada con menos frecuencia, como un fondo semanal ($f \approx 52$): diez días siguen redondeando a una sola
observación, y $T = N$.

Así que una comparación entre dos análisis tiene que coincidir en el horizonte, además de en la ventana y en el nivel —y, como un mismo
horizonte implica un $n$ distinto para un $f$ distinto, también en la frecuencia observada de la serie.

!!! info "Cómo comprobar un caso concreto"

    Toma el recuento de observaciones que el valor en riesgo publica con sus cifras — `observations`, ya ajustado por el
    horizonte y publicado junto a `horizon_observations` — y multiplícalo por $1 - c$. Un número entero significa que la cifra
    es exactamente la $m$-ésima peor pérdida; cualquier otra cosa significa que es la observación inmediatamente posterior a la $m$-ésima.

    El recuento de observaciones en los metadatos del resultado (`n_observations`, véase [Calidad de datos](../data-quality/index.md)) es
    $N$, contabilizado antes de la composición: es igual a $T$ solo cuando $n = 1$.
