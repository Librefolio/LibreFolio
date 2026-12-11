# 📊 Charts

Below the KPI cards, the **Portfolio Growth** chart and the **Asset Allocation** panel show where your portfolio has been and what it is made of. Both follow the Dashboard's time range and broker filter, and a broker's page shows them for that broker alone.

## 📈 Portfolio Growth {: #portfolio-growth-chart }

How the portfolio grew, in money (**Abs**) or as a rate of return (**%**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-growth" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="📈 Absolute Mode" alt="Growth Chart — Absolute Mode">
     <img class="gallery-img" data-category="dashboard" data-name="main" alt="Growth Chart — Absolute Mode: the Purchase Cost, Returns and Capital areas, the Net Asset Value line and the dashed Deposited Capital line">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="📈 Percentage Mode" alt="Growth Chart — Percentage Mode">
     <img class="gallery-img" data-category="dashboard" data-name="main-pct" alt="Growth Chart — Percentage Mode: the MWRR, TWRR and ROI lines from 0 % at the start of the period">
  </div>
</div>

What each area and line means, and how the lines are drawn: [Growth Chart](growth.md).

## 💰 P&L — the money you made {: #pnl-mode }

The third view of the same chart: the money the portfolio made, as a line, as candles or as bars of the cash that
moved.

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-pnl" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active chart-crop-container" data-title="Line" alt="P&L mode, Line view">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-line" alt="The Portfolio Growth chart in P&L mode, Line view: the Total P&L line in green, the dashed grey line at the P&L of the first day in view, and a dashed line per broker">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Candles" alt="P&L mode, Candles view">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-candles" alt="The Portfolio Growth chart in P&L mode, Candles view at 3D: the synthetic P&L candles, the width buttons from 3D to 6M in the top-right corner of the plot, the period labels on the axis, and the Synthetic caption under the chart">
  </div>
  <div class="lf-screenshot-carousel-item chart-crop-container" data-title="Income" alt="P&L mode, Income view">
     <img class="gallery-img" data-category="dashboard" data-name="growth-pnl-income" alt="The Portfolio Growth chart in P&L mode, Income view at 1M: monthly groups of bars for Interest, Fees & taxes below zero, Deposit and Purchase Cost">
  </div>
</div>

When to use each view, and what a candle can and cannot tell: [P&L View](pnl.md).

## 🥧 Allocation Panel {: #allocation-panel }

What the portfolio is made of, by type, sector, area or asset, today (**Now**) and over time (**History**).

<div class="lf-screenshot-carousel" data-carousel="carousel-charts-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <div class="lf-screenshot-carousel-item is-active alloc-crop-container" data-title="Type (Current)" alt="Allocation by Type — Current">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-now" alt="Allocation by Type — Current">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Sector (Current)" alt="Allocation by Sector — Current">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-now" alt="Allocation by Sector — Current">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Area (Current)" alt="Allocation by Geography — Current">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-now" alt="Allocation by Geography — Current">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Type (Historical)" alt="Allocation History by Type">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-type-history" alt="Allocation History by Type">
  </div>
</div>

The four dimensions, the two rings by type, and how cash is counted: [Allocation Panel](allocation-panel.md).

---

## 🔗 Related

- 💰 **[KPI Cards](../kpi-cards.md)** — Net Worth, Period P&L, Returns
- 💼 **[NAV / Net Worth](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Deposited Capital & Total P&L](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Timing Effect](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Chart internals](../../../developer/frontend/components/charts/index.md)** — for developers: how these charts are built

---

*[⬅️ Back to Dashboard Overview](../index.md)*
