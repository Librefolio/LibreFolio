# 📉 Rendimiento de las posiciones {: #return-of-the-positions }

¿Qué posiciones tuyas lo hicieron mejor que la cartera y cuáles peor? En el Panel, la vista **Tabla** de **Cartera** y de **Periodo** coloca una casilla de verificación en cada fila y, debajo de la tabla, un gráfico **Rendimiento de las posiciones**. La vista **Mapa** no tiene gráfico.

Junto al gráfico se encuentran la asignación por activo, el gráfico circular de hoy y su historial; su insignia **Analizar** abre la pestaña [Asignación](../allocation.md) en la dimensión **Activo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-return-chart" alt="El gráfico Rendimiento de las posiciones con dos posiciones marcadas frente a la línea de la cartera"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ☑️ Compara posiciones

1. Sin ninguna casilla marcada, el gráfico muestra solo la línea de la cartera.
2. **Marca una fila**, en cualquiera de las dos tablas, para añadir una línea de esa posición; marca más para compararlas. Se pueden dibujar hasta 50 posiciones a la vez.
3. Elige la vista con los botones del gráfico, arriba a la derecha: **Abs**, **%** o **Móvil**. Pasa el cursor sobre un botón para leer su nombre. LibreFolio recuerda la vista.

| Vista | Qué muestra una línea |
|---|---|
| **Abs** | La ganancia o pérdida de la posición en dinero, desde el inicio del periodo |
| **%** | Su rentabilidad en *base 100*: cada línea empieza en 100 el primer día, así que 112 significa +12 % sobre la misma base que [Período](period.md#how-to-read-it) |
| **Móvil** | El movimiento del precio del activo en una ventana móvil (más abajo) |

## 👁️ Lee las líneas

- **La leyenda** bajo el título tiene un botón por línea, con el nombre del activo: haz clic en él para ocultar o mostrar la línea.
- **Una bandera** marca una posición que se cerró; su línea termina el día en que se cerró (pasa el cursor sobre el botón para ver la fecha).
- **Una marca de advertencia** señala un precio o un tipo de cambio ausente; la línea omite esos días.
- **Los colores** son los del activo, como en el gráfico circular de asignación junto al gráfico. Dos brókers que tienen el mismo activo comparten el color: la primera línea es continua y la otra discontinua. En [Global](index.md#global-or-broker), el activo tiene una sola línea.
- **El recuadro que sigue al cursor** enumera todas las líneas dibujadas en ese día.
- **Señala una fila** de la tabla, en una vista o en la otra, con el ratón o con la tecla Tab: su porción se ilumina en
  el gráfico circular y, si su línea está dibujada, la línea destaca mientras las demás se atenúan.

??? info "📐 Por qué la línea de la cartera puede diferir de las posiciones"

    La línea de la cartera es la rentabilidad que mide el Panel, la
    [rentabilidad ponderada por tiempo](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md),
    no la ganancia de tus posiciones sobre el capital que emplearon. Por eso las dos pueden diferir, incluso con todas las posiciones
    marcadas; una frase bajo el gráfico lo indica.

    En los días en que tus deudas superan lo que posees no hay rentabilidad ponderada por tiempo, así que la línea tiene un hueco en **%**
    ([Cuándo no se muestra la TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#when-no-twrr)).

---

## 🔄 Móvil — compara activos entre sí

**Móvil** muestra, para cada posición marcada, el porcentaje en que se movió el **precio** del activo en una ventana que se desplaza a lo largo del periodo. Así, los activos comprados en días distintos se comparan en igualdad de condiciones.

- La ventana es la más larga de entre 1 semana, 1 mes, 3 meses y 1 año que encaje en el periodo; 1 semana cuando el periodo sea más corto.
- La fila **Ventana** encima del gráfico ofrece esas cuatro opciones y **Personalizada**: una duración propia en semanas, meses o años. Tu elección se mantiene mientras cambias el periodo y vuelve al modo automático cuando abandonas la página.
- Es **por activo**: dos brókers que tienen el mismo activo comparten una línea. No hay línea de cartera, ya que la cartera no tiene precio.

!!! example "Una ventana de 1 mes"

    La ventana de 1 mes es de 30 días. El 31 de marzo, una línea en +4 % significa que el precio del activo era un 4 % más alto que el
    1 de marzo.

---

## 🔗 Relacionado

- 📋 **[Posiciones](holdings.md)** — la tabla encima del gráfico
- 📈 **[Periodo](period.md)** — lo que ganó cada posición en el periodo
