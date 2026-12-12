# 🔻 Peor realización

La peor realización es, sencillamente, el rendimiento de un solo periodo menos favorable observado realmente en el historial disponible: un hecho observado y no una estimación.

Todas las demás cifras de esta sección se calculan *a partir de* las observaciones. Esta **es** una de ellas.

---

## 🔢 Qué es {: #what-it-is }

Dados los rendimientos de la ventana analizada, la peor realización es su mínimo:

$$
WR = \min_t \; r_t
$$

Si el mismo mínimo se produce en más de una fecha, se informa de la fecha más temprana.

!!! note "Sin observación con pérdidas, no hay peor realización"

    Cuando todos los rendimientos de la ventana son ganancias, el mínimo es positivo y no es una pérdida. En ese caso, la aplicación informa de que no hay **peor realización ni fecha**, y lanza la advertencia *«No hay observación con pérdidas en la ventana seleccionada.»* La cifra solo puede ser cero o negativa, y nunca se muestra como una pérdida que no ocurrió.

No hay ningún nivel de confianza que elegir, ninguna distribución que suponer, ningún promedio. La cifra es un rendimiento que ocurrió, y viene acompañada de **la fecha en que ocurrió**, que es lo que la separa de todos los parámetros de las páginas vecinas. Una fecha se puede consultar. Ancla el número a un evento que la cartera atravesó realmente, en lugar de a una construcción estadística.

---

## 🆚 Frente al valor en riesgo {: #against-value-at-risk }

Su compañero natural es el [valor en riesgo](value-at-risk/index.md), y la pareja funciona por **contraste** más que por repetición:

| | Dice | Naturaleza |
|---|---|---|
| Valor en riesgo | *Uno de cada veinte periodos va peor que esto* | Un umbral, estimado |
| Peor realización | *Y el peor fue este, en esta fecha* | Un único punto, observado |

El valor en riesgo describe una **tasa** y guarda silencio sobre la magnitud más allá del umbral. La peor realización describe una **magnitud** y guarda silencio sobre la tasa: ocurrió una vez, y la cifra no dice nada sobre la probabilidad de que se repita. El [VaR condicional](conditional-value-at-risk.md) se sitúa entre ambos, promediando toda la cola en lugar de leer su límite o su extremo.

Juntos acotan la cola: dónde empieza, hasta dónde llega de media y el paso individual más profundo registrado.

---

## 🧭 Distribución o trayectoria {: #distribution-or-path }

Las métricas etiquetadas como *riesgo* se dividen en dos familias que responden a preguntas distintas, y nada en una fila de ocho números indica cuál es cuál.

!!! info "Remezcla los rendimientos y observa qué se mueve"

    **Remezcla el orden de los rendimientos de una cartera y el valor en riesgo no cambia ni una coma, mientras que la caída máxima puede duplicarse.**

    El valor en riesgo, el VaR condicional y la peor realización leen la **distribución**: qué rendimientos se produjeron, en cualquier orden. La [caída máxima](max-drawdown.md), la [caída actual](current-drawdown.md) y las duraciones asociadas a ellas leen la **trayectoria**: el orden en que llegaron.

La peor realización pertenece claramente a la familia de la distribución, y la distinción no es académica. Responde a *¿cuán malo puede llegar a ser un solo periodo?*, mientras que a una cartera no la destruye un mal día, sino una **secuencia** de ellos. Tres pérdidas consecutivas del 5% hacen más daño que una pérdida aislada del 12%, y solo la familia que lee la trayectoria puede distinguirlas.

Leer una cifra de distribución como si describiera la peor experiencia posible es el error que esta sección está organizada para evitar.

---

## 💡 Interpretación {: #interpretation }

Úsala para contrastar las cifras estimadas con la realidad. Un valor en riesgo mucho más moderado que la peor realización no es una contradicción: se supone que el cuantil se supera algunas veces, y esto es lo que supone superarlo en el caso más extremo.

La fecha importa tanto como el valor. Una peor realización procedente de un evento de mercado bien conocido se lee de forma distinta a una de un día sin nada especial, lo que a menudo apunta a algo específico de la cartera: una única posición, una acción corporativa o una anomalía de valoración que merece la pena revisar en [Calidad de datos](data-quality/index.md).

---

## ⚠️ Limitaciones {: #limitations }

!!! warning "Es un extremo, así que la ventana solo puede empeorarla"

    Alargar el periodo analizado nunca puede mejorar esta cifra y solo puede empeorarla: una ventana más larga contiene todas las observaciones que contenía la más corta, además de más oportunidades de encontrar algo peor. Por tanto, comparar peores realizaciones entre carteras carece de sentido a menos que se hayan medido sobre la misma ventana: un historial más largo normalmente parecerá peor solo por ese motivo.

!!! warning "Una sola observación no conlleva frecuencia"

    La cifra se apoya en un único periodo. No dice nada sobre con qué frecuencia se produce un periodo así, si algo cercano a ello ocurrió más de una vez ni cómo se comportó el resto de la cola. Para conocer la forma de la cola en lugar de su extremo, utiliza el [VaR condicional](conditional-value-at-risk.md).

!!! warning "Depende de la duración de un periodo"

    El peor día, la peor semana y el peor mes son cantidades distintas y no se convierten entre sí. La cifra está ligada a la frecuencia de observación de la serie de la que se ha leído; consulta la [Anualización observada](observed-annualization.md) para saber cómo se establece esa frecuencia.

---

## 🔗 Relacionado {: #related }

- 📉 **[Valor en riesgo](value-at-risk/index.md)** — dónde empieza la cola, como tasa en lugar de como hecho
- 🌊 **[VaR condicional](conditional-value-at-risk.md)** — la profundidad media de la cola en cuyo extremo se sitúa esta cifra
- 📉 **[Caída máxima](max-drawdown.md)** — la peor caída acumulada, que lee la trayectoria en lugar de la distribución
- 📊 **[Volatilidad](volatility.md)** — dispersión típica frente a la cual se puede juzgar un extremo
- 🧪 **[Calidad de datos](data-quality/index.md)** — la ventana y la serie sobre las que se tomó el mínimo
