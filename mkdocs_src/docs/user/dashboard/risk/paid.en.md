# ⚖️ Am I Being Paid for This Risk? {: #being-paid }

Risk is worth taking only if it pays. This block sets the return of your portfolio and of each holding against its swings — in a table and in a chart — and, if you choose one, against a benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="The Am I being paid for this risk? block, compared with MSCI World Index: the table opened by the Portfolio and benchmark rows, with Weight, Volatility, Ann. return, Sortino, Sharpe, Beta and Correlation; the risk/return chart with the dots of the holdings and of the portfolio sized by weight, the benchmark's diamond and the dashed line from the risk-free rate; and the notes under the chart" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Volatility** — how much the returns swing over a year → [Volatility](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Ann. return** — the average return, scaled to a year. Measured on less than a year it is a projection, not what was actually returned, and it can fall below −100 %: the column's help then says so. → [Observed Annualization](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — the return earned for each unit of downward swings → [Sortino Ratio](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — the return earned for each unit of swings, up or down → [Sharpe Ratio](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — how much a holding moves when the benchmark moves → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlation** — how closely a holding moves with the benchmark → [Correlation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Difference**, **Tracking error** and **Information ratio** — with a benchmark, in the three boxes under **Compared with**, each with a sentence that reads it and the period it covers: how far your portfolio ended above or below it over the period, in percentage points; how far the two drifted apart, over a year; and how regular that gap was. If a holding has its first price inside the period, the boxes still cover all of it, while the **Beta** and **Correlation** of each holding start on the day all of them have a price. → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Return by year** — the bars beside the risk/return chart: your portfolio's return in each calendar year beside the benchmarks' → [Return by year](#by-year)
- **Compared with** and the dashed line — your benchmark, and the line between better and worse paid → [Benchmark Selection](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**How to read it**

- **Choose a benchmark** in **Compared with** — a tracker of a broad world index is the most meaningful. It applies to every Risk page, and adds the **Beta** and **Correlation** columns.
- **The risk-free rate** beside **Compared with** draws the start of the dashed line and enters Sharpe and Sortino → [The Risk-Free Rate](index.md#risk-free-rate)
- **Above the dashed line**, a dot was better paid for its risk than the benchmark — or, with no benchmark, than your portfolio.
- **Click** a column title to sort the table, or a row to find its dot in the chart. Hover a title (on a phone, press and hold it) for what it measures.
- **The Portfolio row** follows the portfolio as you really held it, day by day, with your purchases and sales. Dividends and interest count in it.
- **A holding's row** reads that asset's own price over the period: dividends and coupons are not counted yet.

---

## 📊 Return by year {: #by-year }

The bars answer «how did each year go?», since your portfolio exists. They **do not follow the period** chosen at the top of the page. On a wide screen they stand beside the risk/return chart; on a narrower one they come first, above it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-bars" alt="The Return by year bars: one group per calendar year, the portfolio beside the benchmarks, a badge above the chart for each series, and a star on a year that is not whole" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Turn a series on or off with its badge. The benchmarks are the assets marked «benchmark»; the one in **Compared with** comes first, and the first three start on.
2. When the years do not all fit, the chart opens on the latest ones: drag it, or use two fingers on a phone, to see the earlier ones.
3. Point at a year to read the figures. A year marked \* is not whole: the tooltip says from when to when.

If a benchmark has no bar in the years on screen, a **Sync** button appears under the chart: it downloads that benchmark's prices for those years, then the bars are drawn again. Nothing is downloaded on its own.

It helps when the asset already existed in those years and LibreFolio has no prices for it. A younger asset keeps those years empty.

!!! example "A portfolio opened in May 2022"

    Its 2022 group is marked \*, because it starts in May. A benchmark has no bar in a year it had no prices: it is not a zero.

---

## ⏳ The same chart through time {: #through-time }

The table and the chart can be read on any day of your period. Each dot is then measured on the **window**: the days that end on that date.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid-time" alt="The risk/return chart with its time bar below: the dots of the holdings, the portfolio and the benchmark, each with its two error bars, the quadrants, and the dashed line with its fainter copy of three months earlier" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

1. Choose the **Window**: 3 months, 6 months, 1 year, the page's whole **Period**, or your own from 3 months to 3 years.
2. Drag the time bar, or press ▶ to watch the dots move. All the way to the right is the latest day.
3. Under **Quadrant centre**, with a benchmark, choose what splits the chart into four: the benchmark, your portfolio, or today's benchmark held still.

**What you see**

- **Measured on** says which day and window the figures belong to. **Not today** tells you the bar is in the past.
- **The two error bars** of a dot say how uncertain its two figures are. On a short window the return is mostly chance.
- **The fainter dashed line** is the line of three months earlier.
- **The weights** are today's on the latest day, and that day's elsewhere.

!!! example "A dot on 1 March"

    With a window of 1 year, the dot of a fund on 1 March 2025 is measured from March 2024 to March 2025. Its tooltip adds what the fund returned over those days.

??? info "A holding is missing from the chart"

    - It does not have a whole window of prices yet. A note says from which day it appears.
    - One of its prices in the window is saved as zero: correct it on the asset's page.
    - Its row stays in the table, faded. The Portfolio still counts it for the days you held it.
    - A holding you did not have that day is not missing: its dot is hollow, measured on its price, and its name is in italics.

??? info "Beta and correlation of the portfolio near zero"

    A portfolio with a lot of cash moves little with the market. So does one with many movements that are not market moves: transfers between brokers you own in different shares, adjustments, purchases far from the market price. Its beta and correlation then stay near zero, and that is the right figure.

---

*[⬅️ Back to the Risk Tab](index.md)*
