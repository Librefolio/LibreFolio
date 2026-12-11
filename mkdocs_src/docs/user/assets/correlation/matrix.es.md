# 🕸️ Correlación {: #correlation }

Esta sección responde a *¿cuáles se mueven juntos?* — para detectar los activos que en realidad son la misma apuesta y los que amortiguan a los demás.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-correlation" alt="La sección Correlación con cinco activos: la matriz triangular con su leyenda, los cinco botones de orden y las insignias de tipo, sector y región; Los más parecidos emparejan RE Loan Roma con RE Loan Milano en 0,94, casi idénticos, y la lista Los que se compensan está vacía" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Coeficiente de correlación (ρ)** — con qué fuerza se movieron juntos dos activos, de −1 (siempre en sentido opuesto) a +1 (siempre juntos) → [Correlación](../../../financial-theory/technical-analysis/risk-metrics/correlation.md#interpretation)
- **Ordenar por similitud** — el orden predeterminado: los activos muy vinculados quedan uno al lado del otro, de modo que los grupos redundantes aparecen como bloques → [Correlación](../../../financial-theory/technical-analysis/risk-metrics/correlation.md#why-the-matrix-answers-am-i-diversified)

**Cómo leerla**

- **Un cuadrado por cada par**: azul cuando los dos activos se mueven juntos, rojo cuando se mueven en sentidos opuestos, gris cuando se mueven de forma independiente. Pasa el cursor o tócalo para ver el valor en palabras.
- **Empieza por las dos listas**: **Los más parecidos** nombran los pares que son casi la misma exposición; **Los que se compensan** nombran los pares que se amortiguan entre sí. Una lista vacía es un hallazgo. Haz clic en un par para encontrarlo en la matriz.
- **Un guion no es un cero**: el par no se pudo medir — por falta de historial o por un precio que nunca se movió.
- **Los botones de orden** reorganizan la matriz; nunca cambian un valor. Los cinco están siempre ahí —por similitud, tipo, sector, región y nombre—; el que no tiene datos para la selección aparece atenuado y, al tocarlo, indica por qué: no se conoce el tipo, el sector o la región de estos activos, o sus detalles aún se están cargando o no se han cargado —recarga la página para intentarlo de nuevo.
- **Encima de la matriz**, una fila de insignias por tipo, sector y región indica qué contiene la selección, y cada grupo, cuántos activos abarca.

---

*[⬅️ Volver a la pestaña Correlación](index.md)*
