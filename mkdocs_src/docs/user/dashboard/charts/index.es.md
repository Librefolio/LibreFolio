# 📊 Gráficos

Debajo de las tarjetas de KPI, el gráfico **Crecimiento de la cartera** y el panel **Asignación de activos** muestran por dónde ha pasado tu cartera y de qué está compuesta. Ambos siguen el rango temporal y el filtro de bróker del panel, y la página de un bróker los muestra solo para ese bróker.

## 📈 Crecimiento de la cartera {: #portfolio-growth-chart }

Cómo ha crecido la cartera, en dinero (**Abs**) o como rentabilidad (**%**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Modo absoluto" alt="Gráfico de crecimiento — Modo absoluto">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Gráfico de crecimiento — Modo absoluto: las áreas Coste de compra, Rendimientos y Capital, la línea del Valor neto y la línea discontinua del Capital depositado">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Modo porcentual" alt="Gráfico de crecimiento — Modo porcentual">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Gráfico de crecimiento — Modo porcentual: las líneas MWRR, TWRR y ROI desde 0 % al inicio del periodo">
  </div>
</div>

Qué significa cada área y cada línea, y cómo se dibujan las líneas: [Gráfico de crecimiento](growth.md).

## 💰 P&L — el dinero que has ganado {: #pnl-mode }

La tercera vista del mismo gráfico: el dinero que ha ganado la cartera, como línea, como velas o como barras del efectivo que se movió.

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-pnl" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="Línea" alt="Modo P&L, vista Línea">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Línea: la línea del P&L total en verde, la línea gris discontinua en el P&L del primer día de la vista y una línea discontinua por bróker">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Velas" alt="Modo P&L, vista Velas">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Velas en 3D: las velas sintéticas de P&L, los botones de ancho de 3D a 6M en la esquina superior derecha del gráfico, las etiquetas de periodo en el eje y el texto Sintético bajo el gráfico">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Ingresos" alt="Modo P&L, vista Ingresos">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="El gráfico Crecimiento de la cartera en modo P&L, vista Ingresos en 1M: grupos mensuales de barras de Interés, Comisiones e impuestos por debajo de cero, Depósito y Coste de compra">
  </div>
</div>

Cuándo usar cada vista, y qué puede y qué no puede decir una vela: [Vista P&L](pnl.md).

## 🥧 Panel de asignación {: #allocation-panel }

De qué está hecha la cartera, por tipo, sector, área o activo, hoy (**Ahora**) y a lo largo del tiempo (**Historial**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active alloc-crop-container" data-title="Tipo (Actual)" alt="Asignación por tipo — actual">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-now" alt="Asignación por tipo — actual">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Sector (Actual)" alt="Asignación por sector — actual">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-now" alt="Asignación por sector — actual">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Área (Actual)" alt="Asignación por geografía — actual">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-now" alt="Asignación por geografía — actual">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Tipo (Histórico)" alt="Historial de asignación por tipo">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-history" alt="Historial de asignación por tipo">
  </div>
</div>

Las cuatro dimensiones, los dos anillos por tipo y cómo se cuenta el efectivo: [Panel de asignación](allocation-panel.md).

---

## 🔗 Relacionado

- 💰 **[Tarjetas de KPI](../kpi-cards.md)** — Patrimonio neto, P&L período, Rentabilidades
- 💼 **[NAV / Patrimonio neto](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Capital depositado y P&L total](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Efecto timing](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Funcionamiento interno de los gráficos](../../../developer/frontend/components/charts/index.md)** — para desarrolladores: cómo se construyen estos gráficos

---

*[⬅️ Volver al resumen del panel](../index.md)*
