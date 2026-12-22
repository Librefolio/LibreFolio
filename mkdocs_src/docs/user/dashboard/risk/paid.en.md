# ⚖️ Am I Being Paid for This Risk? {: #being-paid }

Risk is worth taking only if it pays. This block sets the return of your portfolio and of each holding against its swings — in a table and in a chart — and, if you choose one, against a benchmark.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-paid" alt="The Am I being paid for this risk? block, compared with MSCI World Index: the table opened by the Portfolio and benchmark rows, with Weight, Volatility, Ann. return, Sortino, Sharpe, Beta and Correlation; the risk/return chart with the dots of the holdings and of the portfolio sized by weight, the benchmark's diamond and the dashed line from the risk-free rate; and the notes under the chart" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Volatility** — how much the returns swing over a year → [Volatility](../../../financial-theory/technical-analysis/risk-metrics/volatility.md)
- **Ann. return** — the average return, scaled to a year → [Observed Annualization](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md)
- **Sortino** — the return earned for each unit of downward swings → [Sortino Ratio](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md)
- **Sharpe** — the return earned for each unit of swings, up or down → [Sharpe Ratio](../../../financial-theory/technical-analysis/risk-metrics/sharpe-ratio.md)
- **Beta** — how much a holding moves when the benchmark moves → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md)
- **Correlation** — how closely a holding moves with the benchmark → [Correlation](../../../financial-theory/technical-analysis/risk-metrics/correlation.md)
- **Difference**, **Tracking error** and **Information ratio** — with a benchmark, in the three boxes under **Compared with**, each with a sentence that reads it and the period it covers: how far your portfolio ended above or below it over the period, in percentage points; how far the two drifted apart, over a year; and how regular that gap was → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Return by year** — with a benchmark, the bars under the table: your portfolio's return in each calendar year beside the benchmark's and those of the other assets marked as benchmarks. The first three are on, a badge above the chart turns a series on or off, and a year marked \* is not whole → [Beta & Active Return](../../../financial-theory/technical-analysis/risk-metrics/beta-active-return.md#interpretation)
- **Compared with** and the dashed line — your benchmark, and the line between better and worse paid → [Benchmark Selection](../../../financial-theory/technical-analysis/risk-metrics/benchmark-selection.md#the-risk-return-line)

**How to read it**

- **Choose a benchmark** in **Compared with** — a tracker of a broad world index is the most meaningful. It applies to every Risk page, and adds the **Beta** and **Correlation** columns.
- **The risk-free rate** beside **Compared with** draws the start of the dashed line and enters Sharpe and Sortino → [The Risk-Free Rate](index.md#risk-free-rate)
- **Above the dashed line**, a dot was better paid for its risk than the benchmark — or, with no benchmark, than your portfolio.
- **Click** a column title to sort the table, or a row to find its dot in the chart. Hover a title (on a phone, press and hold it) for what it measures.
- **The Portfolio row** follows the portfolio as you really held it, day by day, with your purchases and sales: its figures are *on the real history*. Dividends and interest count in it.
- **A holding's row** reads that asset's own price over the period: dividends and coupons are not counted yet.

??? info "Beta and correlation of the portfolio near zero"

    A portfolio with a lot of cash moves little with the market. So does one with many movements that are not market moves: transfers between brokers you own in different shares, adjustments, purchases far from the market price. Its beta and correlation then stay near zero, and that is the right figure.

---

*[⬅️ Back to the Risk Tab](index.md)*
