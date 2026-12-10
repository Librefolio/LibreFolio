# 🎯 Concentración

La concentración mide hasta qué punto el peso de una cartera se agrupa en unas pocas posiciones, lo que ofrece una lectura que un simple recuento de posiciones no puede proporcionar.

Aquí se aborda mediante **dos** cifras en lugar de una, y es deliberado: la primera cuenta cómo se reparte el dinero; la segunda comprueba si repartirlo ha logrado algo. Leída por sí sola, la primera declarará diversificada una cartera cuando no lo está.

---

## 🔢 La cifra basada en el recuento {: #the-count-based-figure }

El punto de partida es el índice de Herfindahl, la suma de los pesos al cuadrado:

$$
H = \sum_i w_i^{2}
$$

Elevar al cuadrado es lo que la convierte en una medida de concentración: un peso del 50 % contribuye veinticinco veces más que un peso del 10 %, de modo que las posiciones grandes dominan el total de una forma que un simple recuento nunca refleja.

El recíproco lo convierte en algo legible: el **número de activos efectivos**:

$$
N_{eff} = \frac{1}{H}
$$

Responde a lo siguiente: *¿cuántas posiciones de igual tamaño producirían la concentración que tengo realmente?* Diez posiciones del 10 % cada una dan $H = 10 \times 0.1^2 = 0.1$ y, por tanto, exactamente 10. Una posición del 50 % junto con diez del 5 % da bastante menos de once: el número desciende hacia el recuento de las posiciones que realmente importan.

La cifra es intuitiva precisamente porque se expresa en la escala de un recuento, aunque no se comporta en absoluto como uno. Esa lectura depende de que los pesos sumen uno. La página de Riesgo se asegura de que así sea: pondera las posiciones que ha medido sobre su propio total, de modo que su cifra se mantiene entre uno y su recuento. Cuando el efectivo se mantiene en el denominador, los pesos ya no suman uno, y el resultado puede superar directamente el número de posiciones — [Dónde se sitúa el efectivo](#where-cash-sits) aborda ambos casos.

---

## 🙈 Lo que un recuento no puede ver {: #what-a-count-cannot-see }

El número de activos efectivos lee **solo los pesos**. Nunca examina cómo se comportan las posiciones, y ese es su punto ciego: uno completo.

Considere tres carteras, cada una con diez activos equiponderados, que difieren solo en lo correlacionados que están esos activos. Junto a la cifra basada en el recuento, la tabla muestra el **ratio de diversificación**, que compara la volatilidad que habrían tenido las posiciones por separado con la volatilidad de la cartera que forman:

$$
DR = \frac{\sum_i w_i \sigma_i}{\sigma_p}
$$

| Correlación entre posiciones | Número de activos efectivos | Ratio de diversificación |
|---|---|---|
| 0 | **10,00** | 3,15 |
| 0,5 | **10,00** | 1,35 |
| 0,95 | **10,00** | **1,02** |

La cifra basada en el recuento no se mueve ni una centésima. El ratio de diversificación se desploma.

!!! warning "Diez posiciones que se mueven juntas no son diez apuestas"

    Con una correlación de 0,95, la cartera se comporta casi exactamente como una única posición: el ratio de 1,02 indica que repartir el dinero entre diez activos compró una reducción del 2 % de la volatilidad frente a mantener uno de ellos. La cifra basada en el recuento informa de 10,00 en los tres casos, y un lector que solo atendiera a ese número concluiría que las tres carteras estaban igual de bien diversificadas.

    Por eso las dos cifras deben estar en la misma página y leerse de un vistazo. Una mide cómo se **reparte** el dinero; la otra, si el reparto **surtió efecto**.

Los valores medidos anteriores son coherentes con el caso idealizado: para $n$ posiciones equiponderadas de igual volatilidad y correlación por pares constante $\rho$, el ratio es $\sqrt{n / (1 + (n-1)\rho)}$, lo que da aproximadamente 3,16, 1,35 y 1,02 para las tres filas.

---

## 🏦 La misma palabra con dos granularidades {: #two-granularities }

Una cartera puede presentar dos cifras de concentración diferentes en el mismo momento, y ninguna de las dos es incorrecta. Lo que cambia es **qué cuenta como una posición**.

Suponga que el mismo instrumento se mantiene en dos brókeres, con un 6 % y un 4 % de la cartera.

- Contabilizado **por posición**, aporta $0.06^2 + 0.04^2 = 0.0052$.
- Contabilizado **por instrumento**, las posiciones se suman primero hasta el 10 %, lo que aporta $0.10^2 = 0.0100$.

La diferencia es exactamente $2 w_1 w_2$, que siempre es positiva. Por tanto, la perspectiva por instrumento **siempre** informa de la concentración más alta y, como la cifra de activos efectivos es el recíproco, la perspectiva por posición **siempre** informa del número más tranquilizador.

!!! info "Dos preguntas, no dos respuestas"

    *¿Cuánto estoy concentrado por posición?* y *¿cuánto estoy concentrado por instrumento?* son preguntas distintas, y una cartera repartida entre brókeres las responde de forma diferente por construcción. La perspectiva por instrumento es la que se corresponde con la exposición de mercado: el mismo fondo mantenido en dos cuentas es una sola apuesta, por muchas filas que ocupe.

    Cuando dos cifras discrepan, lo que hay que establecer es qué granularidad contabilizó cada una, no cuál es correcta.

Una cifra calculada sobre posiciones es verificable en este punto: los informes de cartera y de bróker de LibreFolio construyen su índice de Herfindahl a partir de pesos por posición, y una posición allí se identifica por **ambos**: su instrumento y su bróker.

---

## 🪙 Dónde se sitúa el efectivo {: #where-cash-sits }

El efectivo debe tratarse de algún modo, y la elección cambia el resultado. LibreFolio toma dos decisiones, una por cada cifra.

**En la página de Riesgo**, el número efectivo de posiciones se mide únicamente sobre las posiciones que tienen precio, cada una ponderada sobre su total: el efectivo y las posiciones sin una serie de precios no entran en su denominador; el banner de la parte superior de la página nombra las posiciones excluidas. La cifra es, por tanto, la lectura simple de un recuento de posiciones iguales, y nunca supera las posiciones medidas.

**En los informes de cartera y de bróker**, la regla se declara en el propio código: los pesos son el valor de la posición sobre el **NAV total**, y el efectivo está *incluido en el denominador, pero no es en sí mismo un término del índice*. Ese denominador tiene que ser positivo: con un NAV total —el patrimonio neto— igual o inferior a cero no hay peso, por lo que los informes no dan ni el peso de la posición más grande ni un índice (ambos nulos), en lugar de una cifra dividida por un sustituto arbitrario.

Merece la pena explicar la consecuencia, porque va en una dirección que la mayoría de los lectores no adivinaría. El efectivo diluye todos los pesos sin aportar un cuadrado propio, así que mantener más efectivo **reduce** el índice y, por tanto, **eleva** el recuento de activos efectivos. Una cartera que mantiene la mitad de su valor en efectivo parece mejor diversificada que las mismas posiciones sin él.

Con esa regla, el efecto es mayor que *parecer mejor*. Sea $s$ la parte invertida de la cartera, de modo que $s = 1 - \text{fracción de efectivo}$ y los pesos sumen $s$ en lugar de uno. Añadir efectivo a un conjunto fijo de posiciones multiplica el índice por $s^{2}$ y el recuento de activos efectivos por $1/s^{2}$; para $n$ posiciones equiponderadas, eso es exactamente

$$
N_{eff} = \frac{n}{s^{2}}
$$

Dos posiciones y nada de efectivo dan 2,00. Las mismas dos posiciones dan 8,00 con la mitad del valor en efectivo, aproximadamente **11,4** con algo más de la mitad en efectivo, y 200 con el noventa por ciento en efectivo. Una cartera de dos posiciones puede, por tanto, arrojar una cifra muchas veces mayor que dos, y no hay límite superior en absoluto: a medida que el efectivo se acerca a la totalidad de la cartera, el recuento diverge.

Los pesos desiguales tiran en la dirección opuesta, así que una cartera desequilibrada que mantiene poco efectivo puede seguir arrojando menos activos efectivos que el número de posiciones que tiene. No obstante, la inflación en sí siempre está presente, y la lectura habitual —un valor entre uno y el número de posiciones— describe solo el caso sin efectivo.

Eso es defendible —el efectivo es genuinamente una posición no concentrada y, de hecho, reduce la exposición a cualquier instrumento individual—, pero es una suposición, no un hecho neutro, y leer una cifra de concentración sin conocer esa suposición invita a sacar la conclusión equivocada. Dos carteras con posiciones idénticas y saldos de efectivo distintos no están igual de diversificadas en su capital invertido.

---

## 💡 Interpretación {: #interpretation }

Lea las dos cifras como un par, en este orden:

1. **Activos efectivos frente al número real de posiciones.** En la página de Riesgo, la cifra nunca supera las posiciones medidas: **por debajo** del recuento, los pesos están desequilibrados y unas pocas posiciones sostienen la cartera independientemente de cuántas filas tenga; **en** el recuento, los pesos son uniformes. En los informes de cartera y de bróker, donde el efectivo permanece en el denominador, una cifra **por encima** del recuento es el efectivo, y no dice nada sobre cómo se reparten los pesos.
2. **Ratio de diversificación.** Un valor cercano a 1 significa que las posiciones se mueven como una sola, y que el reparto aportó poco. Cuanto más por encima de 1, más se compensan unas posiciones con otras.

La segunda cifra es la que puede contradecir a la primera, y es la contradicción la que aporta la información. Una cartera puede estar perfectamente equilibrada en pesos y no estar diversificada en esencia: es el resultado habitual de mantener varios fondos que siguen mercados solapados.

Ninguna de las dos cifras dice nada sobre **qué** posiciones impulsan el riesgo. Esa atribución es la [Contribución al riesgo](risk-contribution.md), y el comportamiento por pares que subyace a ambas es la [Correlación](correlation.md).

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Los pesos por sí solos pueden resultar tranquilizadores"

    La cifra basada en el recuento es una función de los pesos y nada más. No puede distinguir una cartera genuinamente variada de un conjunto de posiciones casi idénticas, y no es evidencia de diversificación por sí misma.

!!! warning "Tener en cuenta la correlación no significa anticipar el futuro"

    El ratio de diversificación depende de volatilidades y correlaciones estimadas sobre una ventana, y estas cambian, normalmente en la dirección menos conveniente, ya que las correlaciones tienden a aumentar en mercados en tensión. Un ratio cómodo medido durante un periodo tranquilo es una medición de ese periodo. Consulte [Calidad de datos](data-quality/index.md) para ver la ventana sobre la que se calculó cada resultado.

!!! warning "La concentración no es automáticamente un defecto"

    Ninguna de las dos cifras es una puntuación. Una cartera deliberadamente concentrada es una elección, y un recuento elevado de activos efectivos no es un logro en sí mismo: como muestra la tabla anterior, puede presentarlo una cartera que mantiene diez versiones de la misma apuesta.

---

## 🔗 Relacionado {: #related }

- 🔗 **[Correlación](correlation.md)** — el comportamiento por pares que resume el ratio de diversificación
- 🧩 **[Contribución al riesgo](risk-contribution.md)** — qué posiciones soportan el riesgo, una vez combinados los pesos y los movimientos conjuntos
- 📊 **[Volatilidad](volatility.md)** — la magnitud frente a la que se compara el ratio de diversificación
- 🧪 **[Calidad de datos](data-quality/index.md)** — la ventana sobre la que se estimaron las volatilidades y correlaciones
