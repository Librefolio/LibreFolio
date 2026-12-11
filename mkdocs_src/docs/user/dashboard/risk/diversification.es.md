# 🧩 ¿Estoy tan diversificado como creo? {: #diversification }

Tener muchas posiciones no es lo mismo que estar diversificado. Este bloque muestra qué posiciones soportan realmente tu riesgo y cuáles se mueven tan juntas que son la misma apuesta.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-diversification" alt="El bloque ¿Estoy tan diversificado como creo?: la frase bajo el título; las tarjetas ¿Cuántas apuestas independientes tengo realmente?, ¿Sirvió de algo repartir el dinero? y ¿Cuánto de mí no se mide aquí?; las posiciones con peso, contribución al riesgo y la barra de dos caras; y ¿Cuáles de estas son la misma apuesta?, con su matriz, Las más parecidas y Las que se compensan" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **¿Cuántas apuestas independientes tengo realmente?** — el número efectivo de posiciones: cuán uniformemente se reparte tu dinero entre las posiciones que tienen precio; el efectivo y las posiciones sin precio quedan fuera, así que nunca supera el número de las que tienen precio → [Concentración](../../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **¿Sirvió de algo repartir el dinero?** — cuánto se amortiguan entre sí tus posiciones: 1 significa que no hay beneficio, un valor más alto significa más, hasta aproximadamente √N para N posiciones → [Concentración](../../../financial-theory/technical-analysis/risk-metrics/concentration.md)
- **¿Cuánto de mí no se mide aquí?** — efectivo, más las posiciones sin precios utilizables → [Calidad de datos](../../../financial-theory/technical-analysis/risk-metrics/data-quality/exclusions.md#excluded-weight)
- **Peso** y **contribución al riesgo** — la parte de tu dinero y de tu riesgo que corresponde a cada posición → [Contribución al riesgo](../../../financial-theory/technical-analysis/risk-metrics/risk-contribution.md)
- **¿Cuáles de estas son la misma apuesta?** — cuán estrechamente se mueve cada par de posiciones → [Correlación](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)

**Cómo leerlo**

- **Una barra roja larga** a la derecha marca una posición que concentra más riesgo del que sugiere su peso; cuando alguna destaca, la frase bajo el título la nombra.
- **En la matriz**, los pares azules se mueven juntos, así que tener ambos aporta poco; los pares rojos se mueven en direcciones opuestas y se amortiguan entre sí. Sus cinco botones de ordenación —por similitud, tipo, sector, región y nombre— están siempre ahí; aquel para el que tus posiciones no tienen datos aparece atenuado y, al tocarlo, explica por qué.
- **Pasa el cursor por un cuadrado** para ver su valor en palabras. Las listas *Las más parecidas* y *Las que se compensan* destacan los pares que vale la pena revisar.

---

*[⬅️ Volver a la pestaña Riesgo](index.md)*
