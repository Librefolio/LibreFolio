# 🌊 VaR condicional

El VaR condicional toma el relevo exactamente donde se detiene el valor en riesgo: mide la pérdida media en los casos en que el umbral de valor en riesgo se superó de hecho.

[Valor en riesgo](value-at-risk/index.md) dice **dónde comienza la cola**. Esta cifra dice **cuán profunda es**. Esa es toda la diferencia, y por eso esta es la cifra con la que abre la sección.

---

## 🔢 Fórmula {: #formula }

En el nivel de confianza $c$, el VaR condicional es la pérdida esperada **dado** que la pérdida superó el valor en riesgo:

$$
CVaR_c = E\left[\, L \mid L \ge VaR_c \,\right]
$$

Empíricamente, es el promedio de las pérdidas en la cola más allá del umbral — la media de los casos adversos, en lugar de la frontera de los casos adversos.

Como promedia una región en lugar de leer un punto, aporta información que el cuantil no puede: dos carteras con el **mismo** VaR pueden tener valores de VaR condicional muy diferentes, una superando el umbral por poco y la otra por mucho. Nada en la primera cifra las distingue; esta sí.

!!! tip "También recompensa la diversificación de manera consistente"

    Hay una segunda razón, más técnica, por la que la práctica del riesgo se orientó hacia los promedios de la cola. Un cuantil puede comportarse de forma perversa cuando se combinan carteras: es posible que el VaR de una cartera combinada supere la suma de los VaR de sus partes, lo que indicaría que diversificar aumentó el riesgo. Un promedio sobre la cola no tiene ese defecto, lo que lo convierte en la cifra de mejor comportamiento cuando se compara el riesgo entre composiciones.

---

## 🔬 Cómo se calcula el promedio de la cola {: #how-the-tail-average-is-taken }

La cola rara vez contiene un número entero de observaciones. Con un nivel de confianza del 95% a lo largo de unos cientos de periodos, la frontera de la cola cae **entre** dos pérdidas observadas, y la observación situada en esa frontera pertenece a la cola solo en parte.

Por tanto, el promedio pondera esa observación de la frontera por la fracción de la misma que realmente queda más allá del umbral, en lugar de contar por igual todas las observaciones de la cola. Tratar una observación incluida parcialmente como incluida por completo arrastra el promedio hacia la frontera —es decir, hacia la pérdida menos severa de la cola— y, por tanto, reporta una cola menos profunda de lo que es.

---

## 📐 El estimador coherente {: #the-correction }

El cálculo es el estimador coherente de Acerbi y Tasche (Rockafellar y Uryasev). Con las $T$ pérdidas ordenadas de la peor a la menos grave,
$m = (1 - c) \cdot T$ y $k = \lfloor m \rfloor$:

$$
CVaR_c = \frac{1}{m} \left( \sum_{j=1}^{k} L_{(j)} + (m - k)\, L_{(k+1)} \right)
$$

la suma de las $k$ peores pérdidas más la fracción $m - k$ de la siguiente, dividida por $m$.

!!! example "250 días al 95 %"

    $m = 12.5$ y $k = 12$: las doce peores pérdidas cuentan enteras, la 13.ª cuenta la mitad, y el total se divide
    entre 12,5.

!!! warning "Un promedio uniforme lee la cola como menos profunda"

    Contar entera la observación del límite da a cada observación de la cola el mismo peso, y esa observación es la
    menor pérdida de la cola. En 2000 series simuladas el promedio uniforme resultó más bajo que el coherente
    en cada una de ellas, en torno al 0,27 % de su valor de media: presenta el caso adverso medio como más suave de lo que dicen los datos.

La diferencia entre ambos crece con el nivel de confianza: cuanto más alto es el nivel, menos observaciones hay en la cola,
y la única observación parcialmente incluida pesa más en el promedio. Al 99 %, un puñado de observaciones decide
la cifra.

El [valor en riesgo](value-at-risk/index.md) junto a esta cifra es la observación en la posición $\lceil m \rceil$ — véase
[Qué observación es el VaR](value-at-risk/order-statistic.md#what-the-correction-changes). Los dos responden a preguntas
distintas: esta, cómo se promedia la cola; aquella, dónde empieza la cola.

---

## 💡 Interpretación {: #interpretation }

Interprete esta cifra como *lo grave que resulta cuando las cosas van mal* — el resultado medio entre los peores casos de la ventana, no el peor de ellos.

- Siempre es al menos tan severa como el valor en riesgo del mismo nivel, porque promedia valores que están todos más allá de ese umbral.
- La diferencia entre ambas es informativa en sí misma: un VaR condicional muy por encima de su valor en riesgo describe una cartera cuyos casos adversos, cuando llegan, son mucho peores de lo que sugiere el umbral.
- Al igual que el cuantil que extiende, lee la **distribución** y no la secuencia: reordenar los rendimientos observados no cambia la cifra. La visión dependiente de la trayectoria corresponde a [Caída máxima](max-drawdown.md) y [Caída actual](current-drawdown.md), y una imagen completa necesita ambas.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "La cola se estima a partir de pocas observaciones"

    Por definición, solo una pequeña fracción de la ventana queda más allá del umbral y, al 99%, esa fracción es muy pequeña. Por tanto, la cifra es la menos estable de las medidas de la distribución: puede cambiar de forma apreciable a medida que llegan nuevas observaciones, y dos ventanas adyacentes pueden discrepar más de lo que sugiere su diferencia de longitud.

!!! warning "Sigue acotada por la historia que se le proporcionó"

    Promediar la cola no hace aparecer pérdidas que la cartera nunca experimentó. Si la ventana no contiene ningún episodio severo, la cola que promedia es leve: la medida informará con honestidad sobre una historia que simplemente no ha sido puesta a prueba. Una [Repetición histórica](historical-replay/index.md) o un [Choque hipotético](hypothetical-shock.md) es la forma en que un escenario fuera de la ventana entra en el análisis.

!!! warning "Describe la severidad, no la probabilidad"

    La cifra está condicionada a que se alcance la cola. No dice nada sobre qué tan probable es eso más allá del nivel de confianza que la definió, ni nada sobre cuándo —los periodos malos se agrupan, y ningún resumen de la distribución captura eso.

---

## 🔗 Relacionados {: #related }

- 📉 **[Valor en riesgo](value-at-risk/index.md)** — el umbral más allá del cual promedia esta cifra
- 📉 **[Caída máxima](max-drawdown.md)** — la peor caída acumulada a lo largo de la trayectoria
- 📊 **[Volatilidad](volatility.md)** — dispersión en ambas direcciones, en lugar de solo la cola de pérdidas
- ⚡ **[Choque hipotético](hypothetical-shock.md)** — un escenario que la historia observada nunca contuvo
- 🧪 **[Calidad de datos](data-quality/index.md)** — la ventana de la que se extrajo la cola
