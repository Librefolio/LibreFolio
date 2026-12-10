# 🔬 FIFO Lot Analysis

FIFO lot analysis is the **per-lot** complement to [Weighted Average Cost (WAC)](../../weighted-average-cost.md).

WAC answers: _"What is my blended average cost for this position?"_ FIFO lot analysis answers a different question: _"How is each individual purchase batch performing through time?"_

Instead of merging all acquisitions into one pool, LibreFolio tracks each lot through its own lifecycle — **open**, **partially closed**, **fully closed** — and matches sells in **FIFO** order (first in, first out) or in **LIFO** order (last in, first out): the lots panel computes both and switches between them (see [FIFO or LIFO](#fifo-or-lifo)).

!!! info "Complement, not replacement"

    WAC is aggregate and position-level. FIFO lot analysis is granular and lot-level. Both views are useful: one for blended cost basis, one for economic attribution lot by lot.

---

## 💡 What is FIFO Lot Analysis?

A **lot** is one acquisition batch: for example, one BUY of 100 shares, or one transfer-in that preserves historical cost basis.

When a SELL occurs, the still-open lots are closed in the order of the method: in FIFO the oldest first, in LIFO the most recent first. This creates a lot-by-lot history:

- how much of each lot is still open
- how much has already been sold
- how much sale proceeds that lot has generated
- how much income was earned while that lot was held
- how much return came from price change versus cash income

This makes FIFO lot analysis especially useful when two positions in the same asset were bought at very different prices or dates.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-gantt-chart" alt="Lot Life & Custody timeline — each bar is one lot, colored by custodian broker, thickness proportional to held quantity">
</div>

The **Lot Life & Custody** timeline above makes the lifecycle visual: each bar is one lot, colored by the broker currently holding it, with thickness proportional to the quantity still held in that segment. A bar that ends mid-chart is a fully closed lot; a bar reaching "today" is still open.

---

## 🔀 FIFO or LIFO { #fifo-or-lifo }

A matching method decides **which open lot an outflow closes**: a sale, an outgoing adjustment, the purchase that
covers a short, a transfer to another broker. It never decides which lots exist.

| | FIFO | LIFO |
|---|---|---|
| An outflow closes | the oldest open lot first | the most recent open lot first |
| Order of the queue | opening date, then lot id, ascending | opening date, then lot id, descending |

**The lots are the same in both methods.** A lot is born of an inflow — a purchase, an incoming adjustment — so its
opening date, quantity and cost do not depend on the method. What changes is how much of each lot is still open, what
each closure realizes, and when.

A position closed in full realizes the same total in both methods; while it is open, the realized share and the open
cost differ.

!!! example "Two lots, one sale"

    With the example of [Taxation](../../../../fundamentals/taxation.md#italy) — 10 units at 100, 10 at 120, 10 sold at
    130 — FIFO realizes $10 \times (130 - 100) = 300$ and keeps the lot at 120 open. LIFO realizes
    $10 \times (130 - 120) = 100$ and keeps the lot at 100.

Three rules hold in both methods:

- **The queue is per broker.** A sale closes the lots held at the broker that sells.
- **Within one day, inflows come before outflows.** Transaction dates carry no time: a purchase and a sale of the same
  day are applied purchase first, whatever order they were recorded in.
- **Selling and buying back the same day** on a broker that allows short selling therefore draws a long lot, opened
  and closed that day, with the same realized result a short would have had.
- **A transferred lot keeps its purchase date** in the queue of the broker it reaches, when both brokers are in the
  analysis. Seen from one broker only, the units arrive without a purchase date and the lot is born on the day they
  arrive, so the Dashboard and a broker's page can close a different lot.

Italian law names LIFO for the self-declared regime and the weighted average cost for the managed one; see
[Taxation](../../../../fundamentals/taxation.md#italy) for the sources and the limits of LibreFolio's matching.

---

## 📚 From Lots to Aggregate Metrics

Lot-level returns can be rolled up into an aggregate return series, but **percentages must not be added directly**.

LibreFolio uses this exact aggregate rule across displayed lots:

$$
\text{AggregatePnL}(t) = \sum_i \left(\text{PnL}_i(t) + \text{Income}_i(t)\right)
$$

$$
\text{AggregateOpeningValue}(t) = \sum_i \text{OriginalCost}_i
$$

$$
\text{AggregateReturn}(t) = \frac{\text{AggregatePnL}(t)}{\text{AggregateOpeningValue}(t)}
$$

This lot-level view helps explain **where** return came from. Higher-level metrics such as [ROI](../../portfolio-engine/roi.md) and [TWRR](../../portfolio-engine/twrr.md) answer broader portfolio questions:

- **ROI** focuses on gain relative to invested capital
- **TWRR** neutralizes external cash-flow timing
- FIFO lot analysis explains contribution and path **inside** a position

The FIFO engine produces lots and closures; every price it values them with comes from the unified resolver ([Price Resolution](../../portfolio-engine/price-resolution.md)), and so does the [estimated-at-cost](estimated-at-cost.md#estimated-at-cost) fallback.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-table" alt="Unified Lots Table — one row per lot with opening date, total return, current value, custody and status, the exact per-lot rows the aggregate formulas above sum over">
</div>

The **Unified Lots Table** lists exactly the per-lot rows $i$ that the aggregate formulas above sum over — opening date, total return, current value, custody, and status, all filterable to the same visible lot set used by the charts.

---

## 📝 Worked Example

??? example "Example: two lots, one dividend, one market price"

    Assume same stock, same currency, `qbq = 1`.

    | Date | Event | Lot A Open Qty | Lot B Open Qty | Notes |
    |------|-------|----------------|----------------|-------|
    | Jan 2 | BUY 100 @ $10 | 100 | 0 | Lot A opens with original cost $1,000 |
    | Feb 10 | BUY 50 @ $14 | 100 | 50 | Lot B opens with original cost $700 |
    | Mar 15 | DIVIDEND $30 | 100 | 50 | Both lots are still open |
    | Apr 1 | Market price = $16 | 100 | 50 | Evaluate both lots |

    **Step 1 — Allocate dividend pro-rata**

    $$
    w_A = \frac{100}{100 + 50} = \frac{2}{3}
    \qquad
    w_B = \frac{50}{100 + 50} = \frac{1}{3}
    $$

    $$
    \text{Income}_A = 30 \times \frac{2}{3} = 20
    \qquad
    \text{Income}_B = 30 \times \frac{1}{3} = 10
    $$

    **Step 2 — Open Return for each lot**

    $$
    \text{RelativeReturn}_A = \frac{16}{10} - 1 = 60.00\%
    $$

    $$
    \text{RelativeReturn}_B = \frac{16}{14} - 1 \approx 14.29\%
    $$

    **Step 3 — Market value and Total Return**

    $$
    \text{OpenValue}_A = 100 \times 16 = 1,600
    \qquad
    \text{OpenValue}_B = 50 \times 16 = 800
    $$

    Since no shares were sold yet, proceeds and realized P&L are both zero.

    $$
    \text{TotalPnL}_A = (1,600 - 1,000) + 20 = 620
    $$

    $$
    \text{TotalReturn}_A = \frac{620}{1,000} = 62.00\%
    $$

    $$
    \text{TotalPnL}_B = (800 - 700) + 10 = 110
    $$

    $$
    \text{TotalReturn}_B = \frac{110}{700} \approx 15.71\%
    $$

    **Step 4 — Aggregate return across displayed lots**

    $$
    \text{AggregateReturn} = \frac{620 + 110}{1,000 + 700} = \frac{730}{1,700} \approx 42.94\%
    $$

    Even though both lots belong to same asset, their returns differ because they were opened at different prices.

---

## 🔗 Related

- 🧮 **[Return per Lot](lot-returns.md)** — Open Return, Total Return, `qbq` scaling
- 💱 **[Lots in Another Currency](lots-in-another-currency.md)** — each leg at its own rate
- 🛟 **[Estimated at Cost](estimated-at-cost.md)** — days with no price at all
- 💸 **[Income Allocation](income-allocation.md)** — dividends and interest, lot by lot
- 🧾 **[Costs and Net Metrics](costs.md)** — fees and taxes, gross and net
- 📊 **[Weighted Average Cost (WAC)](../../weighted-average-cost.md)** — blended cost basis view
- 🔁 **[Buy & Sell](../../../../instruments/transaction-types/buy-sell.md#fifo-matching)** — brief FIFO matching overview
- 💸 **[Dividend & Interest](../../../../instruments/transaction-types/dividend-interest.md)** — source of asset-linked income events
- 💰 **[Taxation](../../../../fundamentals/taxation.md)** — capital gains, matching methods, and the Italian rule (LIFO in the self-declared regime)
- ⚙️ **[Lots Analysis Service](../../../../../developer/backend/transactions/lots_analysis_service/index.md)** — developer implementation deep-dive
