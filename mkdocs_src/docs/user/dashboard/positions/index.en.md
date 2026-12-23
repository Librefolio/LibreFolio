# 🔍 Positions & Analysis

The **Positions** tab shows what you hold, what each position earned in the period and, one click away, the lots
behind any position. Each broker's page has the same tab for that broker alone, with the same table settings.

---

## 🎛️ Choosing a view

Three switches sit above the table; on a phone they have a line of their own, under the title.

- **Portfolio / Period**: what you own, or what each position earned in the period.
- **Global / Broker** (the globe and the briefcase): one row per asset, or one row per asset and broker.
- **Table / Map** (the two icons): a table or a chart.

In a table, **the eye icon** shows, hides or reorders the columns, and **Reset layout** restores them. The
**See all** badge opens the Assets page. LibreFolio remembers your choices on this device.

To dig into a position, open its **⋮** menu in a table, or right-click it in any view (on a phone, press and hold its
row):

- **Analyze Lots** opens the [Lots Analysis](lots.md) below the positions;
- **View Asset** opens the asset's page.

### 🌐 Global or Broker {: #global-or-broker }

When the same asset sits at two brokers or more, **Broker** (the default) shows a row for each broker, and
**Global** one row for the asset. The switch appears only when the Dashboard shows two brokers or more.

A **Global** row is the **sum of its brokers**: each broker keeps its own purchase cost, lots and sales.

- **Quantity, Value, P&L, Δ1, income and costs** are added up.
- **Percentages are worked out from the sums**, never averaged.
- **PMC** is the total cost over the total quantity; **Yield on Cost** the brokers' income over the total cost.
- **The Broker column** shows the icons of the brokers that hold the asset; hover them for their names.
- **The Return of the positions chart** draws one line per asset.

!!! example "A percentage from the sums"

    A position is +10 % on 1,000 € at one broker and −10 % on 9,000 € at another. In **Global** it is **−8 %**
    (−800 € on 10,000 €), not 0 %.

!!! example "A sale keeps its broker's cost"

    You buy 10 at 100 € at one broker and 10 at 200 € at another, then sell 5 at 250 € at the second. In **Period**
    the sale realises +250 €, not the +750 € a single queue would give.

!!! note "Canadian taxable accounts"

    For Canadian taxes the cost of an investment (*adjusted cost base*) is one average over all your taxable accounts,
    whatever the broker. **Global** shows that average only until your first sale: from then on, each sale uses its own
    broker's cost. After the sale above, **Global** is left with 2,000 € for 15 units; the Canadian rule gives 2,250 €.

    LibreFolio does not work out your taxes. See the official guide to capital gains ([English](https://www.canada.ca/en/revenue-agency/services/forms-publications/publications/t4037/capital-gains.html),
    [French](https://www.canada.ca/fr/agence-revenu/services/formulaires-publications/publications/t4037/gains-capital.html))
    and a [worked example with two brokers](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/).

A transfer between two brokers you see moves nothing out of the asset.

---

## 📋 Holdings — what you own {: #holdings }

What you own on the end date, as a table or as a map.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-holdings" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-holdings-table" data-title="📋 Table" alt="The Positions tab on Portfolio, table view: one row per asset and broker with its value, weight, P&L and yield columns">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-holdings-map" data-title="🗺️ Map" alt="The Positions tab on Portfolio, map view">
</div>

The columns, the Yield on Cost and how to read them: [Holdings](holdings.md). The return of each position against
the portfolio: [Return of the positions](return-chart.md).

## 📈 Period — what each position earned {: #performance }

What each position earned in the period, as a table or as a chart.

<div class="lf-screenshot-carousel" data-carousel="carousel-positions-period" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="positions-performance-table" data-title="📈 Table" alt="The Positions tab on Period, table view: one row per position of the period with its Period P&L split into unrealized change, sales, income and fees">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="positions-performance-map" data-title="📊 Map" alt="The Positions tab on Period, map view">
</div>

The columns, and what belongs to no position: [Period](period.md).

## 🔬 Lots Analysis (FIFO / LIFO) {: #fifo-lots-analysis }

The lots behind one position, in FIFO or LIFO.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-panel" alt="The Lots Analysis panel of one asset: its warnings folded at the top, the Avg. Cost / Market Price chart with a bubble per lot, and the Lot life & custody bars below" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

How to open it and choose the method: [Lots Analysis](lots.md); what each of its
[five blocks](lot-blocks.md) shows.

---

## 🔗 Related

- 💰 **[KPI Cards](../kpi-cards.md)** — the same results for the whole portfolio
- 💸 **[Transactions](../../transactions/index.md)** — the Dashboard's **Transactions** tab lists the operations of
  the selected range and brokers
- 🛠️ **[Technical details](../../../developer/frontend/pages/index.md#dashboard)** — for developers: how the
  Positions tab and the lots panel work inside

---

*[⬅️ Back to Dashboard Overview](../index.md)*
