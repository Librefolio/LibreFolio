# 📉 ¿Cuánto puede doler? {: #how-much-can-it-hurt }

¿Cuánto podrías perder y qué tan mal ha ido hasta ahora? Cada cifra de esta sección es algo que tu cartera vivió realmente en el periodo; los depósitos y retiros no cuentan como ganancias ni pérdidas.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="El bloque ¿Cuánto puede doler?: las tarjetas Un mal día, Treinta malos días y La peor caída, cada una con su importe, y sus líneas de detalle (el peor día y cuándo, los peores 30 días y cuándo, las fechas de la peor caída y cuánto duró, recuperación necesaria, Caída en riesgo, Promedio más allá del umbral, Índice de Ulcer); después Tiempo pasado por debajo del máximo, y la Distribución de rentabilidades diarias con el umbral VaR" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Un mal día**, **Treinta malos días** — tu pérdida media en el peor 5 % de los días, o en el peor 5 % de los tramos de 30 días → [VaR condicional](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Umbral VaR** — en *Distribución de rentabilidades diarias*: la pérdida diaria que solo el peor 5 % de los días llegó a superar; una línea discontinua lo marca en el gráfico, y al pasar el cursor sobre una barra se indica cuántos días cayeron en ella y si queda más allá del umbral; la rueda del ratón o dos dedos hacen zoom en el gráfico, y con muchas barras aparece un control deslizante debajo → [Valor en riesgo](../../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **Los mejores días** — en el mismo gráfico, la cola derecha en verde: la ganancia que solo el mejor 5 % de los días llegó a superar, el espejo del umbral VaR; la línea bajo el gráfico indica dónde empieza, y al pasar el cursor sobre una barra verde se indica que está entre los mejores días
- **El peor día** — bajo *Un mal día*: el peor día del periodo, y cuándo fue → [Peor realización](../../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **Los peores 30 días** — bajo *Treinta malos días*: el peor tramo de 30 días por el que pasó realmente la cartera, y cuándo fue. *Treinta malos días* en sí es un promedio del peor 5 %, que ningún tramo concreto llegó a registrar
- **La peor caída** — la caída más profunda desde un máximo hasta un mínimo posterior, cuándo empezó y terminó, y cuánto duró → [Caída máxima](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Caída en riesgo** — cuánto por debajo de su máximo se encontraba la cartera, dejando aparte su peor 5 % de días → [Caída en riesgo](../../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Promedio más allá del umbral** — cuánto por debajo de su máximo se encontraba, en promedio, en esos peores días → [Caída en riesgo condicional](../../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Por debajo del máximo, hoy** — cuánto por debajo de su último máximo se encuentra hoy la cartera → [Caída actual](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Índice de Ulcer** — bajo *La peor caída*, junto a Caída en riesgo: cuán profundas y cuán largas fueron las caídas; cuanto más bajo, más tranquilo → [Índice de Ulcer](../../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**Cómo leerlo**

- **Horizontes distintos**: las tarjetas van de un día a un mes hasta la peor caída, así que nunca las sumes.
- **El importe** junto a cada porcentaje es esa pérdida aplicada a tu patrimonio neto.
- **Todas las tarjetas tienen la misma estructura**: un título y un subtítulo, el porcentaje con su importe y, después, filas de detalle con el nombre a la izquierda y la cifra a la derecha. Una fecha se escribe tal como la escribe tu idioma.
- **Por debajo del máximo, hoy** aparece solo mientras tu cartera esté por debajo de su último máximo.
- **Los iconos ? y ⓘ** junto a una cifra abren su página de teoría.

---

*[⬅️ Volver a la pestaña Riesgo](index.md)*
