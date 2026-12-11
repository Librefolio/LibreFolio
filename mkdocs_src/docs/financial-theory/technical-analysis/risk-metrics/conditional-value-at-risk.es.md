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

## 📐 La corrección y qué le hace a su cifra {: #the-correction }

Este es un cambio en una cifra que puede que ya haya visto. El estimador anterior tomaba un promedio **uniforme** sobre la cola; el actual aplica la ponderación fraccionaria descrita anteriormente.

!!! warning "La nueva cifra no es meramente diferente — es menos optimista"

    La corrección desplaza el VaR condicional **hacia arriba en todos los niveles de confianza**, en cada muestra de un estudio de medición de 2.000 series simuladas: 2.000 de 2.000, sin una sola excepción en ninguna dirección.

    Esa dirección es lo importante. La cifra anterior **subestimaba la cola**: presentaba el caso adverso promedio como más leve de lo que indicaban los datos. Un usuario que ve subir este número no está viendo una nueva metodología producir una diferencia arbitraria — está viendo una estimación optimista sustituida por una precisa.

La magnitud de la antigua subestimación se midió en alrededor del **0,27%** en las 2.000 muestras de ese estudio (el código documenta esto como el sesgo del estimador anterior).

**Se espera que el desplazamiento aumente con el nivel de confianza**, y la razón se desprende del mecanismo: cuanto mayor es el nivel, menos observaciones quedan en la cola, de modo que la única observación incluida parcialmente representa una mayor proporción del promedio. Al 99%, un puñado de observaciones decide la cifra, y ponderar mal una de ellas desplaza el resultado más de lo que lo haría al 90%.

!!! info "La cifra corregida es el estimador coherente"

    El cálculo actual es el estimador coherente de Acerbi y Tasche (Rockafellar y Uryasev): la suma de las $k = \lfloor m \rfloor$ peores pérdidas más la fracción $m - k$ de la siguiente, dividida por $m = (1 - \text{confianza}) \times T$.

La cifra del umbral también se desplaza, aunque bajo una condición mucho más estrecha: el [valor en riesgo](value-at-risk/index.md) que se reporta junto a esta cifra cambia solo cuando el número de observaciones es divisible de la manera que exige el nivel de confianza, y cuando lo hace, salta una observación completa en lugar de desplazarse ligeramente. La regla, y cómo comprobar un caso concreto, se expone en [qué cambia la corrección](value-at-risk/order-statistic.md#what-the-correction-changes). Son dos cambios distintos que coinciden en el tiempo: este afecta a cómo se promedia la cola, no a dónde comienza.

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
