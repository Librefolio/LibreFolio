# 📉 How Much Did Each of These Hurt? {: #how-much-did-each-hurt }

This section puts every asset on the same scale of harm: its worst losses in the period, and how far it still stands below its peak.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-hurt-table" alt="The How much did each of these hurt? table: one row per asset with Bad day, Bad month, Worst fall and how long it lasted, Below peak now and Rise to peak" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Tools shown**

- **Bad day** — the average loss on the worst 5% of days (CVaR at 95%) → [Conditional Value at Risk](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Bad month** — the same over real one-month stretches → [Conditional Value at Risk](../../../financial-theory/technical-analysis/risk-metrics/conditional-value-at-risk.md)
- **Worst fall** — the deepest drop from a peak; *lasted N d* counts the days until the asset was back there, or until the end of the period → [Max Drawdown](../../../financial-theory/technical-analysis/risk-metrics/max-drawdown.md)
- **Below peak now** — how far it stands below its highest level in the period → [Current Drawdown](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md)
- **Rise to peak** — the gain needed to get back there: 20% below takes +25% → [What It Takes to Get Back](../../../financial-theory/technical-analysis/risk-metrics/current-drawdown.md#what-it-takes-to-get-back)

**How to read it**

- **Each column is its own horizon**, from a day to the whole period: compare the assets down a column, never add the columns up.
- **Not a ranking**: the table opens in your selection's order. Click a column title to sort it, or hover it (on a phone, press and hold it) for what it measures.
- **On a short period**, **Bad day** and **Bad month** can stay empty while the drawdown columns are filled: they need more history.

---

*[⬅️ Back to the Correlation Tab](index.md)*
