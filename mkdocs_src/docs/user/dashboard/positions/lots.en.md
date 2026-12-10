# 🔬 Lots Analysis (FIFO / LIFO) {: #fifo-lots-analysis }

Which purchases make up a position, where are they held, and how has each one done? The **Lots Analysis** answers lot
by lot: each purchase opens a *lot*, and each sale closes open lots in the order of the method you choose.

<div class="lf-screenshot-carousel" data-carousel="carousel-fifo-lots-analysis" data-carousel-interval="6000" data-show-titles="true" style="margin: 1.5rem 0 2.5rem 0;">
  <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="dashboard" data-name="fifo-lots-panel" data-title="🔍 Overview" alt="FIFO Lots Analysis Overview">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-wac-chart" data-title="📈 WAC / Market Price" alt="WAC and Market Price Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-gantt-chart" data-title="🕒 Lot Life & Custody" alt="Lot Life and Custody Gantt Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-table" data-title="📋 Unified Lots Table" alt="Unified Lots Table">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart" data-title="💰 Value Comparison" alt="Value Comparison Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" data-title="📊 Return Comparison" alt="Return Comparison Chart">
  <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="dashboard" data-name="fifo-lots-custody-modal" data-title="🧾 Lot Detail Modal" alt="Lot Detail Modal">
</div>

---

## 🚪 Open the panel

1. On a position, choose **Analyze Lots** (the **⋮** menu, or a right-click).
2. The panel opens below the positions, for the brokers of the page: your broker filter on the Dashboard, the broker
   itself on its own page. The positions table and its chart stay on screen.
3. **View Asset** (↗) opens the asset; **✕** closes the panel, and so does the browser's back button.

The panel has [five blocks](lot-blocks.md): the price chart, the lot timeline, the lots table, the value comparison
and the detail of one lot.

## ⚖️ FIFO or LIFO

Choose the method in the panel's header:

- **FIFO** (First-In, First-Out): a sale closes the **oldest** open lot first. The panel opens in FIFO.
- **LIFO** (Last-In, First-Out): the **most recent** open lot first, the method Italian law names for the
  self-declared tax regime ([Taxation](../../../financial-theory/fundamentals/taxation.md#italy)).

The lots are the same in both methods, so the lots you picked stay picked. What changes is which lot each sale closed,
and the figures that follow. Within one day, purchases count before sales. The choice is not saved.

!!! example "One sale, two methods"

    You buy 10 shares in January at 100 € and 10 in June at 120 €, then sell 10 in September at 130 €. In FIFO the
    sale closes the January lot: +300 €. In LIFO it closes the June lot: +100 €.

## 🎁 Rewards in the lots

When the position has [**Rewards**](../../../financial-theory/instruments/transaction-types/reward.md) (staking,
airdrops), the header shows **Rewards apart** / **Rewards in lots**:

- **Rewards apart**: each reward opens a lot of its own, at its value on receipt.
- **Rewards in lots**: the units of each reward join, in proportion, the lots held the day before, at no cost. Each lot
  then shows what its units really cost you, counting the rewards they produced.

A reward with no lot to join keeps its own, at a cost of zero, with a note. The choice is not saved, and goes back to
**Rewards apart** when you open another asset or change the brokers.

---

## 🔗 How the blocks work together

- **One selection**: click bubbles, bars or table rows to pick lots; with none picked, every visible lot counts.
  **Open / Closed**, on the timeline, filters every block.
- **Double-click to jump**: from a chart marker to the lots of that transaction, from a timeline bar to its table
  row, and back.
- **Full broker amounts**: on a broker you co-own, your share is not applied here, unlike the KPI cards and Holdings.

🔗 **Theory**: [FIFO Engine](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/index.md) ·
[FIFO Lot Analysis](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md) ·
[FIFO matching](../../../financial-theory/instruments/transaction-types/buy-sell.md#fifo-matching) ·
[Taxation](../../../financial-theory/fundamentals/taxation.md)

---

## ⚠️ When the panel warns you

- **A folded banner** lists what is missing (a rate, a price, a purchase cost), with a chip per affected lot that
  finds its bubble. For an exchange rate it has the Dashboard's buttons: **Add pair** or **Sync rates**. It also lists
  income and costs that no lot could take, such as a dividend paid after every lot was sold.
- **A red message** means the quantities or transfers of some transactions do not add up, so the lots cannot be
  rebuilt. It lists each transaction to fix, with **Go to transaction**. Meanwhile the panel hides the lots and keeps
  only the **Avg. Cost** lines and the **Market Price**.
- **Valued at cost**: before the asset's first price, its lots are valued at what they cost, with no market gain or
  loss, and the banner names those days.

Each method has its own banner: with lots in two currencies, a rate may be missing in one method and not in the
other. Fix what is missing as for the [Data Quality banner](../index.md#data-quality-banner).

---

## 🔗 Related

- 🧩 **[The five blocks](lot-blocks.md)** — each chart and table of the panel
- 📋 **[Holdings](holdings.md)** — the positions the panel opens from
