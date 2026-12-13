# 📈 How Did Each One Move? {: #how-did-each-move }

This section is the other side of the one above: for each selected asset, its best moments over the period and what its days were like.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-move-table" alt="The How did each one move? table: one row per asset with Best day, Best 30 days and Largest rally with their dates, Gains / losses, Positive days and Semi-dev." style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Best day** — the best single day of the period, with its date under the figure → [Best Day](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-day)
- **Best 30 days** — the best 30 days the asset really went through, with the dates: the twin of **Bad month**, on the same overlapping one-month stretches. It can be negative: an asset that only fell still has a best stretch → [Best 30 Days](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#best-30-days)
- **Largest rally** — the largest rise from a low to a later high, with its dates and how long it lasted: the twin of **Worst fall** → [Largest Rally](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#largest-rally)
- **Gains / losses** — for every euro lost on the bad days, how many were gained on the good ones: *1.22×* means 1.22 gained for every 1 lost. A bad day is one below your [risk-free rate](../../dashboard/risk/index.md#risk-free-rate) → [Gains Against Losses (Omega)](../../../financial-theory/technical-analysis/risk-metrics/omega-ratio.md)
- **Positive days** — the share of the days with a gain; a day at exactly zero does not count → [Positive Days](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-days)
- **Semi-dev.** — the semi-deviation: how much the asset swings on the way down, on a yearly basis, in the same unit as the volatility → [Downside Deviation](../../../financial-theory/technical-analysis/risk-metrics/sortino-ratio.md#downside-deviation)

Four more columns are hidden at first: open the column toggle in the section's header, beside the manual icon, to show them.

- **Average day ±** — the average up day and the average down day → [Average Day](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-day)
- **Positive streak** — the longest run of days in a row with a gain, with its dates → [Positive Streak](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#positive-streak)
- **Below peak, avg.** — how far below its highest level the asset stood on an average day of the period: the whole time spent under a peak, not only the worst fall. An asset that never fell shows 0.0% → [Below the Peak, on Average](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#average-drawdown)
- **Extreme days** — how much more often very large days, up or down, came than a bell curve would give: *1×* is the bell curve, *2.4×* means fatter tails → [Extreme Days](../../../financial-theory/technical-analysis/risk-metrics/return-shape.md#extreme-days)

**How to read it**

- **Compare the assets down a column**, never add the columns up: a day, 30 days and the whole period are different horizons.
- **Not a ranking**: the table opens in your selection's order. Click a column title to sort it, or hover it (on a phone, press and hold it) for what it measures.
- **A dash says why.** Hover or tap it: an asset that never gained in the period has no best day, no average up day and no streak; one with no losing day has no average down day; one with no day below your risk-free rate has no **Gains / losses**; one whose price never moved has no **Extreme days**.
- **An asset that never rose** shows **0.0%** under **Largest rally**, with no dates: a measured zero, not a missing figure.
- **On a short period**, **Largest rally** and **Below peak, avg.** can be the only figures filled: the other columns need more history.
- **Same days as the table above.** Every figure is measured over the same period as *How much did each of these hurt?*, and choosing a benchmark under *Compared with* never changes this table.

---

*[⬅️ Back to the Correlation Tab](index.md)*
