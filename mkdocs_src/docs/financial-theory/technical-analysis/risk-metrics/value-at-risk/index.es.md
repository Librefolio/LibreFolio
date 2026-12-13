# 📉 Valor en riesgo

El valor en riesgo responde a una pregunta deliberadamente estrecha: en un horizonte dado y a un nivel de confianza elegido, ¿cuál es la pérdida que no debería superarse?

Lo estrecho es lo importante, y también es la trampa. El VaR marca **dónde comienza la cola** — es un umbral, no un máximo, y no dice nada sobre lo que queda más allá.

---

## 🔢 Fórmula {: #formula }

A un nivel de confianza $c$, el valor en riesgo es el cuantil de la distribución de pérdidas:

$$
VaR_c = \inf\left\{\, \ell : P(L \le \ell) \ge c \,\right\}
$$

En la práctica se trata de un ejercicio de ordenación: las pérdidas observadas en la ventana analizada se ordenan y la cifra se lee en la posición que indica el nivel de confianza — qué posición, y sobre cuántos valores, está en [Qué observación es el VaR](order-statistic.md).

El resultado es una **afirmación de frecuencia**. Al 95%, dice que en 19 de cada 20 periodos la pérdida no es peor que la cifra reportada — y que en el restante sí es peor, en una cuantía que esta medida no indica.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="El bloque ¿Cuánto puede doler? de la pestaña Riesgo del Panel: las tarjetas Un mal día y Treinta malos días, La peor caída y Bajo el máximo, hoy, el gráfico bajo el agua del tiempo pasado bajo el máximo, y el histograma de rentabilidades diarias con una línea discontinua en el umbral del VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El histograma de la parte inferior es la muestra ordenada vista de lado: la línea discontinua es el valor en riesgo, y el 5% de los días a su izquierda es la cola sobre la que no dice nada más. Las dos primeras tarjetas de encima leen en cambio la profundidad de esa cola — el [valor en riesgo condicional](../conditional-value-at-risk.md).

---

## 📜 Medido, no modelado {: #measured-not-modelled }

El valor en riesgo de LibreFolio es **histórico**: es el cuantil empírico de las pérdidas que la cartera experimentó realmente. No hay ninguna distribución asumida en él — una elección deliberada frente a la alternativa más común, en la que se asume que los rendimientos se distribuyen normalmente y el cuantil se lee de esa curva.

!!! warning "El supuesto gaussiano falla exactamente cuando la cifra importa"

    Los rendimientos reales del mercado tienen **colas más gruesas** que una distribución normal: los movimientos extremos ocurren con más frecuencia, y son mayores, de lo que permite la curva de campana. Un VaR gaussiano paramétrico, por tanto, promete que los peores días son más raros de lo que son — y hace esa promesa con mayor confianza en los niveles de confianza altos, que son precisamente los que se usan para pensar en crisis.

    Es una medida de riesgo que resulta tranquilizadora en proporción a lo equivocada que está. El enfoque empírico no puede cometer ese error, porque nunca afirma una forma: cuenta lo que ocurrió.

La ventaja se gana, no es gratuita, y el precio está en la misma página que el beneficio:

!!! warning "No puede mostrarte una pérdida que nunca has vivido"

    Un cuantil empírico está acotado por la muestra de la que se extrae. Un historial corto, o uno tranquilo, produce un valor en riesgo tranquilo — no porque la cartera sea segura, sino porque todavía no se ha observado nada peor. Una ventana que no contiene ninguna crisis no contiene pérdidas del tamaño de una crisis.

---

## 💡 Interpretación {: #interpretation }

Lee la cifra como *con qué frecuencia*, nunca como *cuánto en el peor caso*:

- **Es un umbral, no una cota.** Las pérdidas más allá de él no quedan excluidas — por construcción, se espera que ocurran a la tasa indicada.
- **No dice nada sobre la profundidad más allá.** Dos carteras pueden reportar el mismo VaR mientras una lo supera moderadamente y la otra catastróficamente. Esa diferencia es para lo que sirve el [VaR condicional](../conditional-value-at-risk.md), y es la razón por la que esta sección comienza con esa cifra en lugar de esta.
- **Es una tasa, no un calendario.** «Un periodo de cada veinte» no significa un periodo malo cada veinte. Los periodos malos llegan en racimos, y un cuantil no tiene memoria del orden.

Esa última propiedad separa esta medida de la mitad de la sección: **si se baraja el orden de los rendimientos observados, el valor en riesgo no se mueve en absoluto.** Lee la distribución, no la secuencia.

Las cifras que leen la secuencia — [Caída máxima](../max-drawdown.md) y [Caída actual](../current-drawdown.md) — pueden cambiar por completo con el mismo barajado. Ninguna de las dos visiones es completa por sí sola, y por eso se publican ambas.

La observación individual menos favorable se reporta como cifra propia, [Peor realización](../worst-realization.md): donde el valor en riesgo dice *uno de cada veinte periodos va peor que esto*, aquella dice *y lo peor fue esto, en esta fecha*.

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Silenciosa más allá del umbral"

    La medida se detiene en la frontera de la cola. Si las pérdidas más allá son algo peores o muchas veces peores es información que no proporciona, y ningún nivel de confianza la recupera. Usa el [VaR condicional](../conditional-value-at-risk.md) para la profundidad.

!!! warning "El nivel de confianza cambia la pregunta, no la precisión"

    Pasar del 95% al 99% no produce una respuesta más precisa; pregunta por un evento más raro, estimado a partir de menos observaciones: una porción más fina del mismo historial.

!!! warning "Un horizonte largo cuenta ventanas superpuestas, no independientes"

    Por encima de un día, la cola se lee de ventanas **superpuestas**: `horizon_compounded_returns` compone cada tramo de $n$ rendimientos consecutivos, empezando una observación después del tramo anterior, así que dos ventanas vecinas comparten $n - 1$ de sus $n$ rendimientos. El recuento $T = N - n + 1$ sobrestima, por tanto, cuánta evidencia independiente respalda la cifra.

    El valor en riesgo a 30 días — la tarjeta Treinta malos días, `historical_var` y `asset_set_var` con un horizonte de 30 días — ilustra la brecha. Un año de días hábiles da $N \approx 252$ y $n = 21$, de donde $T = 232$ ventanas; pero contienen solo unos $252 / 21 = 12$ meses **no superpuestos**.

    La cola del 5% de $T = 232$ son unas 12 ventanas que comparten 20 de sus 21 días: en su mayoría uno o dos tramos malos vistos desde días de inicio adyacentes. El umbral de 20 ventanas compuestas se alcanza a partir de $N = 40$ rendimientos, menos de dos meses independientes.

    La cifra de 1 día no tiene tal superposición: cada una de sus $T = N$ observaciones es un día separado.

    En la misma ventana y nivel de confianza, el valor en riesgo a 30 días es una **estimación mucho más ruidosa** — otra ventana, o un único mes de crisis adicional, la mueve mucho más — y debe leerse como un orden de magnitud, no hasta su último dígito.

!!! warning "Hereda su ventana"

    La cifra se calcula a partir de los rendimientos del periodo analizado, sobre el calendario de observaciones que esas series comparten. La ventana, el recuento de observaciones y la base utilizada se publican con el resultado — véase [Calidad de datos](../data-quality/index.md).

---

## 🔗 Relacionado {: #related }

- 🌊 **[VaR condicional](../conditional-value-at-risk.md)** — hasta dónde llega la cola una vez superado el umbral
- 📉 **[Caída máxima](../max-drawdown.md)** — la peor caída a lo largo del camino, que un cuantil no puede ver
- 📊 **[Volatilidad](../volatility.md)** — la dispersión en su conjunto, en lugar de un punto de la distribución
- ⏮️ **[Repetición histórica](../historical-replay/index.md)** — un episodio concreto en lugar de un estadístico resumen
- 🔻 **[Peor realización](../worst-realization.md)** — la observación individual más profunda, como un hecho fechado en lugar de una tasa
- 🎯 **[Qué observación es el VaR](order-statistic.md)** — la posición leída en la cola y el recuento de ventanas compuestas que hay detrás
- 🧪 **[Calidad de datos](../data-quality/index.md)** — la ventana y las observaciones de las que se leyó el cuantil
