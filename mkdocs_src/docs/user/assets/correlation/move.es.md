# 📈 ¿Cómo se movió cada uno? {: #how-did-each-move }

Esta sección es la otra cara de la anterior: para cada activo seleccionado, sus mejores momentos del periodo y cómo fueron sus días.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="La tabla ¿Cómo se movió cada uno?: una fila por activo con Mejor día, Mejores 30 días y Mayor repunte con sus fechas, Ganancias / pérdidas, Días positivos y Semidesv." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Mejor día** — el mejor día individual del periodo, con su fecha debajo de la cifra → [Mejor día](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Mejores 30 días** — los mejores 30 días que el activo vivió realmente, de un día a otro, con las fechas: el equivalente de **Mal mes**, leído en los mismos tramos superpuestos de un mes. Puede ser negativo: un activo que solo cayó también tiene su mejor tramo → [Mejores 30 días](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Mayor repunte** — la mayor subida desde un mínimo hasta un máximo posterior, con sus fechas y cuánto duró: el equivalente de **Peor caída** → [Mayor repunte](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Ganancias / pérdidas** — por cada euro perdido en los días malos, cuántos se ganaron en los buenos: *1,22×* significa 1,22 ganados por cada 1 perdido. Un mal día es uno por debajo de tu tasa libre de riesgo, del 0 % hasta que establezcas una → [Ganancias frente a pérdidas (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Días positivos** — la proporción de días con ganancia; un día exactamente a cero no cuenta → [Días positivos](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semidesv.** — la semidesviación: cuánto oscila el activo en las bajadas, en términos anuales, en la misma unidad que la volatilidad → [Desviación a la baja](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Otras cuatro columnas están ocultas al principio: abre el interruptor de columnas en la cabecera de la sección, junto al icono del manual, para mostrarlas.

- **Día medio ±** — el día medio al alza y el día medio a la baja → [Día medio](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Racha positiva** — la racha más larga de días consecutivos con ganancia, con sus fechas → [Racha positiva](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Bajo el máximo, media** — cuánto por debajo de su nivel más alto estuvo el activo en un día medio del periodo: todo el tiempo pasado bajo un máximo, no solo la peor caída. Un activo que nunca cayó muestra 0,0 % → [Por debajo del máximo, de media](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Días extremos** — cuánto más frecuentes fueron los días muy grandes, al alza o a la baja, de lo que daría una curva de Gauss: *1×* es la curva de Gauss; *2,4×* significa colas más gruesas → [Días extremos](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**Cómo leerla**

- **Compara los activos en una columna**, nunca sumes las columnas: un día, 30 días y todo el periodo son horizontes diferentes.
- **No es una clasificación**: la tabla se abre en el orden de tu selección. Haz clic en el título de una columna para ordenar la tabla, o pasa el cursor por él (en un teléfono, mantén pulsado) para ver qué mide.
- **Un guion dice por qué.** Pasa el cursor o tócalo: un activo que nunca ganó en el periodo no tiene mejor día, ni día medio al alza, ni racha; uno sin ningún día de pérdida no tiene día medio a la baja; uno sin ningún día por debajo de tu tasa libre de riesgo no tiene **Ganancias / pérdidas**; uno cuyo precio nunca se movió no tiene **Días extremos**.
- **Un activo que nunca subió** muestra **0,0 %** en **Mayor repunte**, sin fechas: un cero medido, no una cifra faltante.
- **En un periodo corto**, **Mayor repunte** y **Bajo el máximo, media** pueden ser las únicas cifras completas: las demás columnas necesitan más historial.
- **Los mismos días que la tabla anterior.** Cada cifra se mide en el mismo periodo que *¿Cuánto dañó cada uno de estos?*, y elegir un índice de referencia en *Comparado con* nunca cambia esta tabla.

---

*[⬅️ Volver a la pestaña Correlación](index.md)*
