# ⏮️ Repetición histórica

La repetición histórica aplica los movimientos de un episodio pasado real a la cartera tal como está compuesta hoy, preguntando qué haría ese mismo episodio ahora.

Es la pregunta *¿qué me haría 2008?* respondida aritméticamente en lugar de con la memoria. El valor de la respuesta depende por completo de entender [de quién es la cartera](#whose-portfolio-is-being-replayed) que se somete a ese episodio. Una posición demasiado joven para el episodio se deja fuera: véase [Posiciones sin suficiente historial](missing-history.md).

---

## 🔢 Cómo se calcula la repetición {: #how-the-replay-is-computed }

Eliges un episodio — un intervalo de fechas — y el análisis toma los rendimientos reales de cada posición en ese intervalo. A cada activo se le asigna una unidad de riqueza al inicio y se capitaliza por su cuenta:

$$
W_i(t) = W_i(t-1) \cdot \left(1 + r_i(t)\right), \qquad W_i(0) = 1
$$

La riqueza de la cartera en cada paso es la suma ponderada de esos índices de riqueza de los activos, más la proporción en efectivo:

$$
W_p(t) = c + \sum_i w_i \, W_i(t)
$$

y el rendimiento de la cartera para el período es el cambio en esa riqueza:

$$
r_p(t) = \frac{W_p(t)}{W_p(t-1)} - 1
$$

La proporción en efectivo $c$ toma por defecto lo que dejen libre las ponderaciones de los activos, $c = 1 - \sum_i w_i$, y se exige que las ponderaciones más el efectivo sumen $1$. Todas las series deben ejecutarse en un calendario común; se rechazan los rendimientos inferiores a $-100\%$ y las ponderaciones negativas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="El bloque ¿Qué pasa si…? del Panel tras una repetición histórica del preajuste Crisis financiera global: un recuadro de un activo dejado fuera por no tener tipo de cambio, su parte del valor contada como efectivo con rendimiento cero; el rendimiento total y el importe; y la tabla de los activos repetidos con ponderación, rendimiento, contribución, impacto y efecto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

En pantalla, la **Contribución** de cada posición es su ponderación por su propio rendimiento durante el episodio, y las contribuciones suman el total: sin reequilibrio, $W_p(T) - 1 = \sum_i w_i \, (W_i(T) - 1)$.

---

## 🧭 Nada se reequilibra {: #nothing-is-rebalanced }

Las ponderaciones $w_i$ multiplican índices de riqueza de los activos que crecen por separado. Solo se imponen las ponderaciones **iniciales**: a partir del segundo período, la composición efectiva es la que haya producido la capitalización.

Eso es deliberado, y es el significado de *comprar y mantener*. Durante un desplome, los activos que más caen se reducen como proporción de la cartera por sí solos — ninguna regla los vende y ninguna regla los repone. Una repetición con reequilibrio compraría lo que ha caído y reportaría un resultado diferente para el mismo episodio.

!!! example "Dos posiciones durante un desplome"

    50 % en una acción que cae un 40 % y 50 % en un bono que sube un 10 %. Tras el episodio la acción vale 0,30 y el bono 0,55: el total es −15 %, y la acción pesa ahora $0.30 / 0.85 \approx 35\%$ de la cartera sin ninguna venta.

!!! info "El efectivo rinde exactamente cero"

    La proporción en efectivo aporta una constante a la riqueza de la cartera en cada período. Durante un desplome, el efectivo conserva su valor y hace que la pérdida de la repetición sea menos profunda de lo que sugerirían por sí solas las posiciones invertidas.

    A lo largo de un tramo largo o inflacionario, un rendimiento nominal cero es una pérdida real que la repetición no muestra, porque la repetición se expresa en términos nominales.

---

## ❓ De quién es la cartera que se repite {: #whose-portfolio-is-being-replayed }

Este es el punto en el que el resultado se malinterpreta con más frecuencia.

!!! warning "Este no es el rendimiento que tuvo tu cartera"

    La repetición proyecta las posiciones **de hoy** hacia atrás. Responde *¿cómo le habría ido a la cartera que tengo ahora en ese episodio?* — no *¿cómo me fue a mí?* Ambas cosas coinciden solo si la composición nunca cambió.

    El rendimiento pasado real es un hecho documentado y se reporta en otro lugar; esta cifra es una hipótesis sobre una composición que, en muchos casos, no existía en esas fechas.

Hay una segunda consecuencia, más silenciosa. La cartera que se tiene hoy es la que **sobrevivió** a todas las decisiones tomadas desde entonces: las posiciones que se vendieron porque dieron malos resultados no están en ella.

Proyectarla hacia atrás arrastra consigo esa selección, de modo que una repetición de un mal episodio puede parecer más llevadera de lo que el episodio fue en realidad. La aritmética es correcta; se aplica a posiciones elegidas con el beneficio de todo lo que ocurrió después.

---

## 💡 Interpretación {: #interpretation }

La repetición produce un rendimiento compuesto para el episodio y, debajo, un rendimiento para cada posición que repitió. Léelos como una **afirmación condicional**: *esta composición, a través de esas fechas concretas, sin reequilibrio, con el efectivo plano — y plana con él toda posición que el motor [dejó fuera](missing-history.md#what-takes-its-place) — y un proxy solo donde se eligió uno*.

En una selección de activos no hay composición que capitalizar ni nada que se mantenga plano: los rendimientos por activo se sostienen por sí solos, para los activos que pudieron incluirse en la repetición.

Su fortaleza es que cada número que contiene ocurrió: la trayectoria de la caída, el agrupamiento de días malos y la velocidad de la recuperación son los que entregó el mercado, lo que un resumen distribucional no puede replicar. Su debilidad es la imagen especular: es **un** episodio, y la próxima situación de estrés no será una copia de él.

Por lo tanto, una repetición no es un pronóstico ni una probabilidad. Es una medición de la exposición frente a un evento conocido — útil porque el evento es conocido, y limitada por la misma razón.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Un episodio es una muestra"

    Repetir un único tramo histórico dice qué haría ese tramo. No acota lo que podría hacer un tramo futuro: el peor episodio del registro da el peor caso *del registro*.

!!! warning "La composición está fijada en la de hoy"

    Las posiciones abiertas después del episodio, las posiciones cerradas desde entonces y cada cambio de tamaño intermedio están ausentes por construcción. Cuanto más lejos de hoy esté el intervalo de la repetición, más será la cartera de la repetición una construcción en lugar de un historial.

!!! warning "Los rendimientos se toman tal como se miden"

    La repetición prepara sus series de rendimientos como lo hace el resto del análisis, pero sobre la ventana de su episodio y para los activos que repite, con cada proxy en lugar de la posición a la que sustituye.

    Esas series comparten un calendario, construido como se describe en [Calidad de datos](../data-quality/alignment.md#alignment-what-missing-data-actually-costs): cada fecha de la ventana en la que al menos uno de esos activos tiene una cotización propia, conservada siempre que todos ellos puedan valorarse, si es necesario, a un precio arrastrado desde una fecha anterior. Los huecos, los precios arrastrados y la conversión de divisa llegan a la repetición a través de esas series.

---

## 🔗 Relacionado {: #related }

- ⚡ **[Choque hipotético](../hypothetical-shock.md)** — la misma pregunta con un escenario elegido en lugar de uno histórico
- 📉 **[Caída máxima](../max-drawdown.md)** — la peor caída a lo largo de una trayectoria, y [cuánto tardó la recuperación](../max-drawdown.md#recovery-time)
- 📍 **[Caída actual](../current-drawdown.md)** — dónde se encuentra la cartera hoy, antes de aplicar cualquier escenario
- 🧩 **[Contribución al riesgo](../risk-contribution.md)** — qué posiciones soportan el riesgo sobre el que actuaría un episodio
- 🧩 **[Posiciones sin suficiente historial](missing-history.md)** — lo que la repetición deja fuera, lo que mantiene plano en su lugar y el período común que las devuelve
- 🧪 **[Calidad de datos](../data-quality/index.md)** — las series sobre las que se ejecutó la repetición y lo que el análisis reporta sobre ellas
