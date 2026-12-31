# 📈 Period — what each position earned {: #performance }

Which positions made or lost money in the period, and how? **Period** lists every position of the period, open or
closed since, the biggest movers first. LibreFolio computes it the first time you open it, so it can take a moment.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-performance-table" alt="The Positions tab on Period, table view: one row per position of the period with its Period P&L split into unrealized change, sales, income and fees" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📊 Columns

- **Period P&L**, split as on the [Period P&L card](../kpi-cards.md#card-1-period-pl) into **Unrealized change**,
  **Sales**, **Income** and **Costs** →
  [Period P&L](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/index.md)
- **Annualized**: the period result as a yearly rate, over the time the position was held in the period →
  [Net Annualized Return](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md)
- **Δ1** / **Δ1%** for open positions and, hidden at first, **Start Value**, **End Value**, **Oldest open lot** and
  **Status**

!!! example "A position held all period"

    A position worth 1,000 € at the start is worth 1,080 € at the end, and paid 20 € of dividends. Its Period P&L
    is +100 €: **Unrealized change** +80 €, **Income** +20 €.

## 👁️ How to read it {: #how-to-read-it }

- **Closed positions** are in italics, or carry a **Closed** badge in the chart. To list one kind only, show
  **Status** and filter it.
- **A position's Period P&L** can differ from its lifetime gain: only the period counts.
- **Start Value** and **End Value** are worked out as the **Value** in **Portfolio**, so the rows plus the
  **Other Period Effects** add up to the [Period P&L card](../kpi-cards.md#card-1-period-pl).
- **A `—` in Unrealized change** means a value could not be computed, such as a missing exchange rate or purchase
  cost: it is not a zero.
- **Securities moved between two of your brokers** split their result: the sending broker keeps what they did until
  they arrived, the receiving broker what they did after. The total does not change.
- **The percentages**, in the Map and in **Annualized**, are on the value at the start plus everything that entered the
  position during the period. A sale takes nothing off, and a purchase counts the same on the first day or the last.
- **In the Map**, gains stack right of zero and losses left, the net result closing the row.

??? info "`—` in Annualized"

    A position closed in the period after fewer than 30 days held in it shows `—`: too short for a yearly rate to
    mean anything.

---

## 🧩 Other Period Effects

What belongs to no position gets rows of its own:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-fx-on-cash" alt="The Other period effects table under the Period list: FX on cash for two brokers, each with its category and Period P&L" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Row | What it holds |
|---|---|
| **Unallocated income** / **Unallocated costs** | Income and costs recorded without an asset |
| **FX on cash** | What the exchange rates did to cash you hold in another currency, one row per broker whose cash they moved |
| **Transfers at market value** | When you look at only some brokers: the gain of securities moved to or from a broker outside your selection, made before they crossed ([Transfers at market value](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#transfers-at-market-value)) |
| **Other / reconciliation residual** | What is left (below) |

??? info "What goes in the reconciliation residual"

    - A currency exchanged at a cost.
    - The exchange-rate move of cash on its way between two of your brokers.
    - Securities on their way between them on the first or last day of the period.
    - A sale left out of **Sales** because a rate or a purchase cost is missing.
    - The purchase cost of a tiny leftover, 0.00001 units or fewer, which a sale of almost every unit can leave.

    → [FX on cash](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-pnl/other-effects.md#fx-on-cash)

??? tip "🙈 Hide amounts — what the chart still shows"

    With **Hide amounts** on (the eye button in the top bar), the chart's amounts and axis turn into `•••`, as in
    `+€•••`. Signs, currencies, percentages, bar lengths and colours stay, so you still see who gained or lost. See
    [Privacy mode](../../settings/preferences.md#privacy-mode).

---

## 🔗 Related

- 📋 **[Holdings](holdings.md)** — what you own on the end date
- 💰 **[KPI Cards](../kpi-cards.md)** — the Period P&L of the whole portfolio
