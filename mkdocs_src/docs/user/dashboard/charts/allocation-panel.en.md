# 🥧 Allocation Panel {: #allocation-panel }

What is the portfolio made of, and how has that changed? The **Asset Allocation** panel splits it by **Type**,
**Sector**, **Area** or **Asset**, on the last day of the range (**Now**) or over time (**History**). On a narrow card
the four tabs keep only their icons, the same as in the [Allocation tab](../allocation.md#dimensions-and-views): rest on
one, or press it long, for its name.

<div class="lf-screenshot-carousel" data-carousel="carousel-alloc" data-carousel-interval="5000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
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
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Sector (Historical)" alt="Allocation History by Sector">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-sector-history" alt="Allocation History by Sector">
  </div>
  <div class="lf-screenshot-carousel-item alloc-crop-container" data-title="Area (Historical)" alt="Allocation History by Geography">
     <img class="gallery-img" data-category="dashboard" data-name="allocation-geo-history" alt="Allocation History by Geography">
  </div>
</div>

## 🗂️ Four dimensions

| Dimension | What it shows |
|-----|--------------|
| **Type** | What each holding is — its [asset type](../../../financial-theory/instruments/asset-types/index.md), such as Stock, ETF, Bond, Fund, or Crypto — plus **Liquidity** for your cash. Subtypes count with their [family](../../../financial-theory/instruments/asset-types/index.md#families-and-subtypes), such as an **Equity ETF** with your other ETFs. |
| **Sector** | Industry sector: 💻 Technology, 🏦 Financials, 💊 Health Care, etc. |
| **Area** | Where your assets are invested, country by country, according to each asset's geographic distribution |
| **Asset** | How much each single asset weighs: one slice per asset, with **Liquidity** for your cash. See [Asset](#allocation-by-asset). |

## 🕰️ Now and History

- **Now** is the split on the last day of the range. Hover a slice or a country for its percentage and amount; by
  type, the tooltip also shows the asset type as a badge (Liquidity, your cash, has none), and the donut can have
  [two rings](#allocation-type-rings).
- **History** shows how the split shifted, handy to see rebalancing. By type, each family is one area; hovering a date
  lists its subtypes, such as *Generic ETF* and *Equity ETF*.

**No data**, the part with no sector or country on record, is **hatched** in the donut and in **History**
([Unclassified](../allocation.md#filters-outside)). On the **Area** map, the hatched countries are those where you hold
nothing.

The panel remembers the view and the tab in this browser, for each user, and shares them with the broker pages.

To look at only a part of your portfolio, with filters, a table and a class-by-dimension matrix, click the
**Analyze** badge: it opens the [Allocation tab](../allocation.md).

## 🧩 Asset {: #allocation-by-asset }

Which single assets weigh most? **Asset** splits the portfolio asset by asset instead of by category.

- **Now** — a pie with the weight of every asset on the last day of the selected range. Each slice shows its asset's icon — its own, or its type's when it has none or it cannot be loaded; the cash shows the Liquidity one. There is no legend: hover a slice to read the asset type, as a badge, then the name, the share and the amount.
- **History** — how the distribution by asset changed over time. **Closed positions are included**, so an asset you sold still shows in the days you held it.
- **Colours** follow the weight today: the heaviest asset gets the first colour, then the others by weight, then the closed assets, the most recently closed first. The pie, the history and the lines of [Return of the positions](../positions/return-chart.md) use the same colour for the same asset.

## 🍩 Two rings by type {: #allocation-type-rings }

As soon as you hold an asset with a subtype, such as an **Equity ETF** or **Real estate crowdfunding**, the **Now** donut of **Type** draws two rings:

- **Inner ring** — one slice per family, with its icon where it fits: all your ETFs (generic **ETF** and every subtype) together, **Crowdfund** with **Real estate crowdfunding**, and every other type, **Liquidity** included, on its own. These are the families the asset [Type menu](../../assets/create-edit/index.md#choosing-the-asset-type) groups together.
- **Outer ring** — thinner and set apart, it splits each family that holds a subtype into its members, in shades of the family's colour, captioned where there is room. The generic member reads *Generic ETF* or *Generic Crowdfund*.
- **Hover** a slice for its share and amount; on the outer ring, a last line starting with **↳** gives the whole family's share.
- **The legend** lists families only: clicking one hides its slices on both rings.

With no subtype at all, the donut keeps a single ring.

## 💵 Cash as Liquidity

Your cash is the **Liquidity** slice of **Type**, **Sector** and **Asset**; the **Area** map leaves it out, as cash belongs to no country. With the broker filter on, the panel shows only the selected brokers' assets and cash.

## ➖ Negative cash {: #allocation-negative-cash }

Each slice's percentage is its amount divided by the sum of all the slices, cash included, so negative cash changes the shares:

- **Cash below zero, assets above it** — for example €1,500 of stocks with cash at −€500 on an overdraft: the slices add up to €1,000, so **Liquidity** reads −50% and the stocks 150%. The percentages still add up to 100%.
- **Nothing left to share** — when the slices add up to zero or less, no slice has a percentage: €500 of stocks bought on an overdraft of −€500, or a portfolio you emptied, whose only slice is **Liquidity** at zero. Each slice shows `—` instead of a percentage and keeps its amount, and the chart has nothing to draw and says so. In **History**, a day on which the slices add up to zero or less has no percentages either.
- **A tiny leftover** of 0.00001 units or fewer, which a sale of almost every unit can leave, is not a holding: it has no slice.

---

## 🔗 Related

- 💰 **[KPI Cards](../kpi-cards.md)** — Net Worth, Period P&L, Returns
- 💼 **[NAV / Net Worth](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md)**
- 💸 **[Deposited Capital & Total P&L](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/deposited-capital/index.md)**
- 📈 **[TWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md)** · **[MWRR](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/mwrr.md)** · **[Timing Effect](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/timing-effect.md)**
- 🛠️ **[Chart internals](../../../developer/frontend/components/charts/index.md)** — for developers: how these charts are built

---

*[⬅️ Back to Dashboard Overview](../index.md)*
