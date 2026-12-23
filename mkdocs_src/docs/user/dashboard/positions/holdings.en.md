# 📋 Holdings — what you own {: #holdings }

What do you own on the end date, and how is each position doing? **Portfolio** lists one row per asset and broker,
the largest value first.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-holdings-table" alt="The Positions tab on Portfolio, table view: one row per asset and broker with its value, weight, P&L and yield columns" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

At the bottom, in italics, come the positions you **sold out inside the period**. They have no value, weight or
yield, but you can tick them to draw their line in the [chart](return-chart.md), and they have the usual row actions.

---

## 📊 Columns

| Column | What it shows |
|:---|:---|
| **Asset** | The asset, with its type icon |
| **Δ1** / **Δ1%** | Today's move of the unrealized P&L at today's quantity, in money and in % of yesterday's value |
| **Unrealized P&L** / **P&L %** | Current value minus what the open position cost, in money and in % of that cost → [Book Value](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/book-value.md) |
| **Annualized** | Yearly compound return since the first transaction, income and fees included → [Net Annualized Return](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return.md) |
| **YOC** | The last year's dividends and interest per unit, against its average price → [Yield on Cost](#yield-on-cost-yoc) |
| **Value** / **Weight** | What the position is worth, and its share of your Net Worth, cash included |
| **Qty** | Shares, units or coins held |
| **Price** *(hidden)* | The unit price used: the market price, or the price of your last purchase or sale when there is no quote → [Price Resolution](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/price-resolution.md) |
| **Avg. Cost** *(hidden)* | Average purchase price per unit, each purchase at its own date's exchange rate → [Weighted Average Cost](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md) |
| **Oldest open lot** *(hidden)* | Opening date of the oldest lot still open at this broker; a stock split keeps the dates |
| **Brokers** | The broker holding the position |

## 👁️ How to read it

- **Weight counts cash**, so the rows add up to less than 100 % when you hold cash. It shows `—` when your Net Worth
  is zero or below.
- **Avg. Cost keeps each purchase's exchange rate**, while Value uses the end date's: the Unrealized P&L includes
  what the rate did since.
- **Δ1 compares two prices at two exchange rates**: today's price at today's rate against the last market price up to
  yesterday at yesterday's rate.
- **In the Map**, tiles are grouped by broker and asset type (by asset type only in [Global](index.md#global-or-broker)); size is the value, colour the P&L %. Scroll to zoom,
  drag to move, and **Reset zoom** (↺) shows everything again.

!!! note "Canadian taxable accounts"

    Holdings shows cost per broker position. For the same investment held at two brokers, see this [pooled Canadian cost-base example](https://mycostbase.ca/blog/pooled-adjusted-cost-base-multiple-brokerages/).

!!! example "Δ1 of a fund quoted in dollars"

    A fund quoted in USD did not move today, but the dollar gained 1 % on the euro. In a euro portfolio its Δ1% is
    +1 %: only the exchange rate moved.

??? info "➖ Empty cells — when a value is missing"

    - **`—` in Unrealized P&L, P&L % or Avg. Cost**: part of what you paid is unknown (an exchange rate missing on a
      purchase date, or a transfer or adjustment without a cost basis), or the end date's exchange rate is missing.
      The [Data Quality banner](../index.md#data-quality-banner) names what to fix.
    - **`—` in Price, with an Unrealized P&L of `0`**: the asset has no price at all, as when you received it through
      an adjustment or a transfer, so its Value is what it cost you.
    - **Δ1** and **Δ1%** need a market price today and one on or before yesterday: on your portfolio's first day they
      stay empty. **Annualized** needs a position old enough for a yearly rate to mean anything.

---

## 💸 Yield on Cost (YOC) {: #yield-on-cost-yoc }

How much income does each unit pay you, compared with what it cost? **YOC** compares the dividends and interest each
unit received over the **last 365 days** with its average purchase price.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="positions-yoc" alt="The Portfolio table with the YOC column beside Value: a yield for the positions that paid income in the last 365 days, a dash for the others" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! example "A yield on cost of 5 %"

    You bought shares at an average of 20.00 €. Over the last year each share paid 1.00 € of dividends: YOC is 5 %,
    whatever the price today.

- **One value per asset and broker**, over the year that ends on the end date: moving the start date does not change
  it.
- **Gross, not after tax**: separate tax and fee transactions are not subtracted.
- **Hover a value** for the income per unit, the period and the exchange rates used, each payment at its own date's
  rate.
- **Hover the YOC title** (on a phone, press and hold it) for what it measures; **Guide ↗** opens the theory page.
- **`0.00%`** means income recorded at zero, or corrections that cancel it; a plain **`-`** means no income in the
  last year.

🔗 **Theory**: [Yield on Cost](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/yield-on-cost.md)
— the exact rules, and how YOC differs from dividend yield or CAGR

??? info "🚦 A dash with an ⓘ icon — when YOC is unavailable"

    LibreFolio shows no partial YOC. Hover the amber ⓘ for the reason:

    - less than a year of history at this broker and no income yet;
    - a payment with no units held the day before;
    - a purchase, sale, transfer or split history that does not add up;
    - a missing exchange rate, or an unknown average price;
    - corrections in the last year (older negative dividend or interest rows) larger than the income itself.

    Once that is fixed, YOC is computed again.

---

## 🔗 Related

- 📉 **[Return of the positions](return-chart.md)** — the chart under the table
- 📈 **[Period](period.md)** — what each position earned in the period
