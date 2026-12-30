# ⚖️ What Did Each of These Pay for Its Risk? {: #what-did-each-pay }

This section sets risk against reward — how much each asset swung, and what it returned on average per year — in a table and a chart. With a benchmark chosen under *Compared with*, it also shows how each asset moved with it. You can read it [on any day of your period](#through-time).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-risk-return" alt="What did each of these pay for its risk? with S&P 500 as the benchmark: its tinted row opening the table, the time bar, and the chart with the asset circles, the benchmark's diamond and the dashed line" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Volatility** — how much the returns swung, on a yearly basis → [Volatility](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Ann. return** — the *average annual return*: the window's average return, scaled to a year → [Observed Annualization](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — the return earned per unit of downward swing → [Sortino Ratio](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — the return earned per unit of volatility → [Sharpe Ratio](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — with a benchmark: how much the asset moved when the benchmark moved → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Correlation** — with a benchmark: how closely the two moved together → [Benchmark Selection](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#interpretation)
- **Difference**, **Tracking error** and **Information ratio** — with a benchmark: how far each asset ended above or below it over the window, in percentage points; how far the two drifted apart, over a year; and how regular that gap was → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Risk/return line** — with a benchmark: the dashed line drawn through it on the chart → [The Risk/Return Line](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**How to read it**

- **Not a ranking**: the table opens with the benchmark's row, then your selection in its own order. Click a column title to sort it.
- **The window** is what the figures are measured on. Under the table, **Measured on** says which days.
- **On the chart**, further right means more swing and higher means more average return; the benchmark is the diamond. A circle above the dashed line was better paid for its risk than the benchmark. Click a row or a circle to highlight that asset in both.

!!! warning "The average annual return is not the return you lived through"

    On a very volatile asset, the return actually lived through is lower: do not read the height of a dot as what the asset earned. It also comes from prices alone — coupons and dividends are not included yet.

    Under a year, the figure is a projection, not what the asset actually returned, and it can fall below −100 %: the column's help then says so.

## ⏳ The same figures through time {: #through-time }

1. Choose the **Window**: 3 months, 6 months, 1 year, the page's whole **Period**, or your own from 3 months to 3 years.
2. Drag the time bar, or press ▶ to watch the dots move. All the way to the right is the latest day.
3. With a benchmark, **Quadrant centre** chooses what splits the chart into four: the benchmark, or today's benchmark held still.

**What you see**

- **A dot** is the window that ends on the day of the time bar, measured on the asset's price.
- **Its two error bars** say how uncertain its two figures are. A short window moves a dot a lot up and down: its return is mostly chance.
- **The fainter dashed line** is the line of three months earlier.

??? info "An asset is missing from the chart"

    - It does not have a whole window of prices yet. A note says from which day it appears.
    - One of its prices in the window is saved as zero: correct it on the asset's page.
    - Its row stays in the table, faded.

## 🎯 Choosing the Benchmark {: #choosing-the-benchmark }

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-benchmark-picker" alt="The Compared with picker open: search, Type and Currency filters, the usable assets, then, read-only, those not usable over this period, each with its reason" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **One benchmark for every risk page**: your choice under *Compared with* also applies to the Dashboard, broker and asset risk pages, so that they stay comparable.
- **Its row opens the table**, with a dash under **Beta** and **Correlation**: the benchmark is not compared with itself. It may also be one of your selected assets.
- **Assets that cannot be measured over the period** are listed apart in the picker, read-only. A benchmark among them stays chosen but is not used until you pick a period that suits it.

---

*[⬅️ Back to the Correlation Tab](index.md)*
