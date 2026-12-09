# 🔍 Posiciones y análisis

La pestaña **Posiciones** muestra lo que tienes, lo que ha ganado cada posición en el periodo y, a un clic, los lotes que hay detrás de cualquier posición, en FIFO o LIFO. La página de cada bróker tiene la misma pestaña solo para ese bróker, con la misma configuración de tabla.

- 📋 **[Posiciones](holdings.md)** — lo que posees en la fecha final
- 📈 **[Periodo](period.md)** — lo que ha ganado cada posición en el periodo
- 🔬 **[Análisis de lotes](lots.md)** — los lotes que hay detrás de una posición, en FIFO o LIFO

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-views" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Cartera (Tabla)" alt="Vista de tabla de cartera">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Cartera (Mapa / Treemap)" alt="Vista de mapa de cartera">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Periodo (Tabla)" alt="Vista de tabla del periodo">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Periodo (Mapa / Gráfico)" alt="Vista de mapa del periodo">
</div>

---

## 🎛️ Elegir una vista

- **[Cartera](holdings.md) / [Periodo](period.md)** alterna entre lo que posees y lo que ha ganado cada posición; **[Global / Bróker](#global-or-broker)** (el globo y el maletín) entre una fila por activo y una fila por activo y bróker; **Tabla / Mapa** (los dos iconos) entre una tabla y un gráfico. En un teléfono, los tres ocupan una línea propia, bajo el título.
- **El icono del ojo** (en Tabla) muestra, oculta o reordena las columnas; **Restablecer diseño** las restaura. La insignia **Ver todo** abre la página de Activos.
- **Para profundizar en una posición**, abre su menú **⋮** en una tabla, o haz clic derecho sobre ella en cualquier vista (en un teléfono, mantén pulsada su fila en una tabla): **Analizar lotes** abre el [Análisis de lotes](lots.md) debajo de las posiciones (tanto en el panel como en la página de un bróker), **Ver activo**, la página del activo.

LibreFolio recuerda tus elecciones.

### 🌐 Global o Bróker {: #global-or-broker }

Cuando el mismo activo está en dos brókeres o más, **Bróker** (la opción predeterminada) muestra una fila por cada bróker, y **Global**, una fila para el activo. El conmutador solo aparece cuando el panel muestra dos brókeres o más; la página de un bróker nunca lo tiene, ya que allí las dos vistas son la misma.

Una fila **Global** es la **suma de sus brókeres**, nunca un recálculo como si todo estuviera en un solo bróker: cada bróker conserva su propio coste de compra, sus lotes y sus ventas.

- **La cantidad, el valor, el P&L, Δ1, los ingresos y los costes** se suman.
- **Los porcentajes se calculan a partir de las sumas**, nunca se promedian. Una posición +10 % sobre 1 000 € en un bróker y −10 % sobre 9 000 € en otro es **−8 %** en Global (−800 € sobre 10 000 €), no 0 %.
- **PMC** es el coste total sobre la cantidad total; **Rendimiento sobre coste**, los ingresos de los brókeres sobre el coste total (`—` cuando un bróker no tiene ninguno que aportar); la rentabilidad **anualizada** también se calcula sobre las sumas.
- **La columna Bróker** muestra los iconos de los brókeres que tienen el activo; pasa el cursor sobre ellos para ver sus nombres.
- **En Periodo**, una venta conserva el coste del bróker que vendió: comprar 10 a 100 € en un bróker y 10 a 200 € en otro, y luego vender 5 a 250 € en el segundo, genera +250 €, no los +750 € que inventaría una única cola. Una transferencia entre dos brókeres que ves no saca nada del activo. Los **Otros efectos del periodo** del mismo tipo también se suman, con los iconos de sus brókeres.
- **El gráfico de Rentabilidad de las posiciones** dibuja una línea por activo, la suma de sus brókeres, en lugar de una línea sólida y otra discontinua superpuestas. Tus selecciones cambian con el conmutador.

LibreFolio recuerda la elección en este dispositivo, igual que las columnas.

---

## 📋 Posiciones — lo que posees {: #holdings }

Lo que posees en la fecha final, con el rendimiento sobre coste: [Posiciones — lo que posees](holdings.md). La rentabilidad de cada posición frente a la cartera: [Rentabilidad de las posiciones](return-chart.md).

## 📈 Periodo — lo que ha ganado cada posición {: #performance }

Lo que ha ganado cada posición en el periodo: [Periodo — lo que ha ganado cada posición](period.md).

## 🔬 Análisis de lotes (FIFO / LIFO) {: #fifo-lots-analysis }

Los lotes detrás de una posición, en FIFO o LIFO: [Análisis de lotes (FIFO / LIFO)](lots.md), y [sus cinco bloques](lot-blocks.md).

## 🔗 Relacionado

- 💰 **[Tarjetas KPI](../kpi-cards.md)** — los mismos resultados para toda la cartera
- 💸 **[Transacciones](../../transactions/index.md)** — la pestaña **Transacciones** del panel lista las operaciones del rango y los brókeres seleccionados
- 🛠️ **[Detalles técnicos](../../../developer/frontend/pages/index.md#dashboard)** — para desarrolladores: cómo funcionan por dentro la pestaña Posiciones y el panel de lotes

---

*[⬅️ Volver al Resumen del panel](../index.md)*
