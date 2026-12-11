# 📉 How Much Can It Hurt? {: #how-much-can-it-hurt }

How much could you lose, and how bad has it already been? Every figure here is something your portfolio really went through in the period; deposits and withdrawals do not count as gains or losses.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-hurt" alt="The How much can it hurt? block: the A bad day, Thirty bad days and The worst fall cards, each with its amount, and their detail lines (the worst day and when, the worst 30 days and when, the worst fall's dates and how long it lasted, recovery needed, Drawdown at risk, Average beyond the threshold, Ulcer index); then Time spent below the peak, and the Distribution of daily returns with the VaR threshold" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **A bad day**, **Thirty bad days** — your average loss on the worst 5% of days, or of 30-day stretches → [Conditional Value at Risk](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **VaR threshold** — the dashed line on *Distribution of daily returns*: the daily loss that only the worst 5% of days went beyond → [Value at Risk](../../../financial-theory/technical-analysis/risk-metrics/value-at-risk/index.md)
- **The best days** — on the same chart, the right tail in green: the gain that only the best 5% of days went beyond, the mirror of the VaR threshold. The line under the chart says where it starts
- **The worst day** — under *A bad day*: the single worst day of the period, and when it was → [Worst Realization](../../../financial-theory/technical-analysis/risk-metrics/worst-realization.md)
- **The worst 30 days** — under *Thirty bad days*: the worst 30-day stretch the portfolio really went through, and when it was. *Thirty bad days* itself is an average of the worst 5%, which no single stretch ever printed
- **The worst fall** — the deepest drop from a high to a later low, when it began and ended, and how long it lasted → [Max Drawdown](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Drawdown at risk** — how far below its peak the portfolio stood, its worst 5% of days aside → [Drawdown at Risk](../../../financial-theory/technical-analysis/risk-metrics/drawdown-at-risk.md)
- **Average beyond the threshold** — how far below its peak it stood, on average, on those worst days → [Conditional Drawdown at Risk](../../../financial-theory/technical-analysis/risk-metrics/conditional-drawdown-at-risk.md)
- **Below the peak, today** — how far below its last high the portfolio stands today → [Current Drawdown](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Ulcer index** — under *The worst fall*, beside Drawdown at risk: how deep and how long the falls were; lower is calmer → [Ulcer Index](../../../financial-theory/technical-analysis/risk-metrics/ulcer-index.md)

**How to read it**

- **Different horizons**: the cards go from a day to a month to the worst fall, so never add them up.
- **The amount** beside each percentage is that loss applied to your net worth.
- **Hover a bar** of the distribution for how many days fell in it, and whether it lies beyond the threshold or among the best days. The wheel or two fingers zoom in; with many bars a slider appears under the chart.
- **Below the peak, today** appears only while your portfolio is below its last high.
- **The ? and ⓘ icons** next to a figure open its theory page.

---

*[⬅️ Back to the Risk Tab](index.md)*
