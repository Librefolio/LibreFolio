# ⚖️ ¿Me pagan por este riesgo? {: #being-paid }

Solo merece la pena asumir riesgo si compensa. Este bloque contrasta la rentabilidad de tu cartera y de cada posición con sus oscilaciones —en una tabla y en un gráfico— y, si eliges uno, con un índice de referencia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="El bloque ¿Me pagan por este riesgo?, comparado con el índice MSCI World: la tabla abierta por las filas Cartera e índice de referencia, con Peso, Volatilidad, Rent. anual, Sortino, Sharpe, Beta y Correlación; el gráfico riesgo/rentabilidad con los puntos de las posiciones y de la cartera dimensionados por peso, el rombo del índice de referencia y la línea discontinua desde la tasa libre de riesgo; y las notas bajo el gráfico" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Herramientas mostradas**

- **Volatilidad** — cuánto oscilan las rentabilidades a lo largo de un año → [Volatilidad](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Rent. anual** — la rentabilidad media, anualizada. Medida en menos de un año, es una proyección y no lo que se rindió de verdad, y puede bajar de −100 %: la ayuda de la columna lo dice entonces. → [Anualización observada](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — la rentabilidad obtenida por cada unidad de oscilación a la baja → [ratio de Sortino](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — la rentabilidad obtenida por cada unidad de oscilación, al alza o a la baja → [ratio de Sharpe](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — cuánto se mueve una posición cuando se mueve el índice de referencia → [Beta y rendimiento activo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlación** — cuán estrechamente se mueve una posición con el índice de referencia → [Correlación](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Diferencia**, **Tracking error** y **Ratio de información** — con un índice de referencia, en los tres recuadros bajo **Comparado con**, cada uno con una frase que lo lee y el periodo que cubre: cuánto terminó tu cartera por encima o por debajo de él en el periodo, en puntos porcentuales; cuánto se alejaron los dos, en un año; y cuán regular fue esa brecha. Si una posición tiene su primer precio dentro del periodo, los recuadros lo cubren igualmente entero, mientras que la **Beta** y la **Correlación** de cada posición empiezan el día en que todas tienen un precio. → [Beta y rendimiento activo](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Rentabilidad por año** — las barras junto al gráfico de riesgo y rentabilidad: la rentabilidad de tu cartera en cada año natural junto a la de los índices de referencia → [Rentabilidad por año](#by-year)
- **Comparado con** y la línea discontinua — tu índice de referencia y la línea entre una mejor y una peor retribución → [Selección del índice de referencia](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**Cómo leerlo**

- **Elige un índice de referencia** en **Comparado con**: un fondo de seguimiento de un índice mundial amplio es lo más significativo. Se aplica a todas las páginas de Riesgo y añade las columnas **Beta** y **Correlación**.
- **La tasa libre de riesgo** junto a **Comparado con** dibuja el inicio de la línea discontinua y entra en Sharpe y Sortino → [La tasa libre de riesgo](index.md#risk-free-rate)
- **Por encima de la línea discontinua**, un punto estaba mejor remunerado por su riesgo que el índice de referencia o, si no hay ninguno, que tu cartera.
- **Haz clic** en el título de una columna para ordenar la tabla, o en una fila para encontrar su punto en el gráfico. Pasa el cursor por un título (en un teléfono, mantén pulsado) para ver qué mide.
- **La fila Cartera** sigue la cartera tal como la tuviste de verdad, día a día, con tus compras y ventas. Los dividendos y los intereses cuentan en ella.
- **La fila de una posición** lee el precio de ese activo durante el periodo: los dividendos y los cupones aún no se cuentan.

---

## 📊 Rentabilidad por año {: #by-year }

Las barras responden a «¿cómo fue cada año?», desde que existe tu cartera. **No siguen el periodo** elegido en la parte superior de la página. En una pantalla ancha están junto al gráfico de riesgo y rentabilidad; en una más estrecha van primero, encima del gráfico.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-bars" alt="Las barras de la Rentabilidad por año: un grupo por año natural, la cartera junto a los índices de referencia, una insignia sobre el gráfico para cada serie y un asterisco en el año que no está completo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Muestra u oculta una serie con su insignia. Los índices de referencia son los activos marcados como «Referencia»; el de **Comparado con** va primero, y los tres primeros empiezan encendidos.
2. Cuando no caben todos los años, el gráfico se abre en los más recientes: arrástralo, o usa dos dedos en un teléfono, para ver los anteriores.
3. Pasa el cursor por un año para leer las cifras. Un año marcado con \* no está completo: la información emergente dice desde cuándo hasta cuándo.

Si a un índice de referencia le falta la barra en los años en pantalla, bajo el gráfico aparece un botón **Sincronizar**: descarga los precios de ese índice para esos años y las barras se vuelven a dibujar. Ninguna descarga empieza por sí sola.

Ayuda si el activo ya existía en esos años y a LibreFolio le faltan sus precios. Un activo más reciente sigue sin barra en esos años.

!!! example "Una cartera abierta en mayo de 2022"

    Su grupo de 2022 está marcado con \*, porque empieza en mayo. Un índice de referencia no tiene barra en un año en el que no tenía precios: no es un cero.

---

## ⏳ El mismo gráfico en el tiempo {: #through-time }

La tabla y el gráfico se pueden leer en cualquier día de tu periodo. Cada punto se mide entonces sobre la **ventana**: los días que terminan en esa fecha.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-time" alt="El gráfico riesgo/rentabilidad con su barra de tiempo debajo: los puntos de las posiciones, de la cartera y del índice de referencia, cada uno con sus dos barras de error, los cuadrantes y la línea discontinua con su copia más tenue de tres meses antes" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Elige la **Ventana**: 3 meses, 6 meses, 1 año, todo el **Periodo** de la página, o una duración a tu elección, de 3 meses a 3 años.
2. Arrastra la barra de tiempo, o pulsa ▶ para ver moverse los puntos. A la derecha del todo está el último día.
3. Con un índice de referencia, en **Centro de los cuadrantes** elige qué divide el gráfico en cuatro: el índice de referencia, tu cartera, o el índice de hoy mantenido fijo.

**Lo que ves**

- **Medido a** dice a qué día y a qué ventana corresponden las cifras. El aviso **no es hoy** indica que la barra está en el pasado.
- **Las dos barras de error** de un punto dicen cuán inciertas son sus dos cifras. Con una ventana corta, la rentabilidad es en gran parte azar.
- **La línea discontinua más tenue** es la línea de tres meses antes.
- **Los pesos** son los de hoy en el último día, y los de ese día en los demás.

!!! example "Un punto el 1 de marzo"

    Con una ventana de 1 año, el punto de un fondo el 1 de marzo de 2025 se mide de marzo de 2024 a marzo de 2025. Su información emergente añade cuánto rindió el fondo en esos días.

??? info "Falta una posición en el gráfico"

    - Todavía no tiene una ventana entera de precios. Una nota dice a partir de qué día aparece.
    - Uno de sus precios en la ventana está guardado a cero: corrígelo en la página del activo.
    - Su fila sigue en la tabla, atenuada. La Cartera la sigue contando para los días en que la tuviste.
    - Una posición que no tenías ese día no falta: su punto está hueco, medido sobre su precio, y su nombre aparece en cursiva.

??? info "Beta y correlación de la cartera cercanas a cero"

    Una cartera con mucha liquidez se mueve poco con el mercado. Lo mismo ocurre con una con muchos movimientos que no son movimientos de mercado: transferencias entre brókeres que tienes en porcentajes distintos, ajustes, compras alejadas del precio de mercado. Su beta y su correlación quedan entonces cerca de cero, y esa es la cifra correcta.

---

*[⬅️ Volver a la pestaña Riesgo](index.md)*
