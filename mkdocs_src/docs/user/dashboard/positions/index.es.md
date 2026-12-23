# 🔍 Posiciones y análisis

La pestaña **Posiciones** muestra lo que tienes, lo que ganó cada posición en el periodo y, a un clic de distancia, los lotes
que hay detrás de cualquier posición. La página de cada bróker tiene la misma pestaña solo para ese bróker, con la misma configuración de tabla.

---

## 🎛️ Elegir una vista

Tres interruptores se sitúan encima de la tabla; en un teléfono tienen una línea propia, debajo del título.

- **Cartera / Periodo**: lo que posees, o lo que ganó cada posición en el periodo.
- **Global / Bróker** (el globo y el maletín): una fila por activo, o una fila por activo y bróker.
- **Tabla / Mapa** (los dos iconos): una tabla o un gráfico.

En una tabla, **el icono del ojo** muestra, oculta o reordena las columnas, y **Restablecer disposición** las restaura. La
insignia **Ver todo** abre la página de Activos. LibreFolio recuerda tus elecciones en este dispositivo.

Para profundizar en una posición, abre su menú **⋮** en una tabla, o haz clic derecho sobre ella en cualquier vista (en un teléfono, mantén pulsada su
fila):

- **Analizar Lotes** abre el [Análisis de lotes](lots.md) debajo de las posiciones;
- **Ver Activo** abre la página del activo.

### 🌐 Global o bróker {: #global-or-broker }

Cuando el mismo activo está en dos brókeres o más, **Bróker** (la opción predeterminada) muestra una fila por cada bróker, y
**Global** una fila para el activo. El interruptor solo aparece cuando el panel muestra dos brókeres o más.

Una fila **Global** es la **suma de sus brókeres**: cada bróker conserva su propio coste de compra, sus lotes y sus ventas.

- **Cantidad, Valor, P&L, Δ1, ingresos y costes** se suman.
- **Los porcentajes se calculan a partir de las sumas**, nunca se promedian.
- **PMC** es el coste total entre la cantidad total; **Rendimiento sobre coste**, los ingresos de los brókeres entre el coste total.
- **La columna Bróker** muestra los iconos de los brókeres que poseen el activo; pasa el cursor sobre ellos para ver sus nombres.
- **El gráfico Rendimiento de las posiciones** dibuja una línea por activo.

!!! example "Un porcentaje a partir de las sumas"

    Una posición tiene un +10 % sobre 1.000 € en un bróker y un −10 % sobre 9.000 € en otro. En **Global** es **−8 %**
    (−800 € sobre 10.000 €), no 0 %.

!!! example "Una venta conserva el coste de su bróker"

    Compras 10 a 100 € en un bróker y 10 a 200 € en otro, y luego vendes 5 a 250 € en el segundo. En **Periodo**
    la venta genera +250 €, no los +750 € que daría una única cola.

!!! note "Cuentas sujetas a impuestos en Canadá"

    Para los impuestos canadienses, el coste de una inversión (*adjusted cost base*) es una única media de todas tus
    cuentas sujetas a impuestos, sea cual sea el bróker. **Global** muestra esa media solo hasta la primera venta: a partir
    de ahí, cada venta usa el coste de su propio bróker. Tras la venta de arriba, en **Global** quedan 2.000 € por 15
    unidades; con la regla canadiense serían 2.250 €.

    LibreFolio no calcula tus impuestos. Consulta la guía oficial de ganancias de capital ([inglés](https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4037/capital-gains.html),
    [francés](https://www.canada.ca/fr/agence-revenu/services/formulaires-publications/publications/t4037/gains-capital.html))
    y un [ejemplo resuelto con dos brókeres](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/) (en inglés).

Una transferencia entre dos brókeres visibles no saca nada del activo.

---

## 📋 Posiciones — lo que posees {: #holdings }

Lo que posees en la fecha final, como tabla o como mapa.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-holdings" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Tabla" alt="La pestaña Posiciones en Cartera, vista de tabla: una fila por activo y bróker con sus columnas de valor, peso, P&L y rendimiento">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Mapa" alt="La pestaña Posiciones en Cartera, vista de mapa">
</div>

Las columnas, el Rendimiento sobre coste y cómo leerlas: [Posiciones](holdings.md). El rendimiento de cada posición frente a
la cartera: [Rendimiento de las posiciones](return-chart.md).

## 📈 Periodo — lo que ganó cada posición {: #performance }

Lo que ganó cada posición en el periodo, como tabla o como gráfico.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-period" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Tabla" alt="La pestaña Posiciones en Periodo, vista de tabla: una fila por posición del periodo con su P&L período desglosado en variación no realizada, ventas, ingresos y comisiones">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Mapa" alt="La pestaña Posiciones en Periodo, vista de mapa">
</div>

Las columnas, y lo que no pertenece a ninguna posición: [Periodo](period.md).

## 🔬 Análisis de lotes (FIFO / LIFO) {: #fifo-lots-analysis }

Los lotes detrás de una posición, en FIFO o LIFO.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="El panel Análisis de lotes de un activo: sus advertencias plegadas en la parte superior, el gráfico de Coste medio / Precio de mercado con una burbuja por lote, y las barras de vida y custodia del lote debajo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Cómo abrirlo y elegir el método: [Análisis de lotes](lots.md); qué muestra cada uno de sus
[cinco bloques](lot-blocks.md).

---

## 🔗 Relacionado

- 💰 **[Tarjetas KPI](../kpi-cards.md)** — los mismos resultados para toda la cartera
- 💸 **[Transacciones](../../transactions/index.md)** — la pestaña **Transacciones** del panel enumera las operaciones del
  rango y los brókeres seleccionados
- 🛠️ **[Detalles técnicos](../../../developer/frontend/pages/index.md#dashboard)** — para desarrolladores: cómo funcionan por dentro la
  pestaña Posiciones y el panel de lotes

---

*[⬅️ Volver al resumen del panel](../index.md)*
