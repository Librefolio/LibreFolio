# 🧩 Lots Analysis — the five blocks

The [Lots Analysis](lots.md) panel shows the lots of one position in five blocks. They share one selection and one
**Open / Closed** filter.

---

## 💹 1. Avg. Cost / Market Price

How does the price compare with what you paid, and where does each lot stand?

- **Market Price**: dashed where LibreFolio estimates it from your last trade →
  [Valuation Price Chain](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/nav.md#valuation-price-chain)
- **Avg. Cost**: one line per broker, and a dashed **Combined** line when the asset sits at several →
  [Weighted Average Cost](../../../financial-theory/technical-analysis/performance-metrics/weighted-average-cost.md)
- **Bubbles**: one per long lot, at its total return, among the markers of your transactions and payments

**How to read it**

- **Abs / %** shows prices or their change from the first point; **Auto / From 0** sets where the axis starts.
- **Bubble colour** is the opening broker; its **size** is the lot's quantity (**Abs**) or its opening value
  (**%**). A **dashed border** means valued at cost.
- **A gap in an Avg. Cost line** is a day whose average cost is unknown: no wrong average is drawn.
- **The Market Price line** covers the whole period: after you sell everything, it runs on to the end date.

## 🕒 2. Lot Life & Custody

When was each lot open, and which broker held it? One **bar** per lot, coloured by the broker holding it and as thick
as the quantity held. It is dashed violet while in transit, with a lane per broker after a transfer.

- **Open / Closed** keeps only open lots, only closed ones, or both.
- **A thinner bar** lost part of its quantity, for example to a partial sale.
- **Click** a bar to select its lot, **double-click** it to find its row in the table.

The **markers on a bar** are the lot's events: ▲ purchase, ▼ sale, ◆ transfer, **+** adjustment in, **×**
adjustment out and │ split. Hover, tap or focus a marker to see what happened, the date, the quantity and the broker.

??? info "Transfers and same-day events on the markers"

    A transfer between your brokers reads **From** and **To**. One with a broker outside the panel names only the
    broker you are looking at. A point where several events fall on the same day lists them all.

## 📋 3. Lots Table

Every lot with its figures, following the panel's filter and selection.

- **Opening Date**, **Total P&L**, **Total return**, **Annualized**, **Current Value**, **Open Quantity** and
  **Custody**, with a **Totals** row →
  [FIFO Lot Analysis](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
- **Income** when a lot received some, and **Fees**, **Taxes**, **Net P&L** and **Net return** when a lot bears costs
  → [Costs & Net Metrics](../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/costs.md#costs-and-net-metrics)
- More columns, such as **Opening Value**, wait behind the eye icon.

**Click** a row to select it, **double-click** to find it in the timeline; the row colour is the opening broker. The
**⋮** menu offers **View lot detail**, **Go to lot in Gantt**, **Go to opening transaction** and **Copy lot
identifier**, a stable reference handy for support.

??? info "🎁 Rewards gathered in one row"

    When two or more lots at a broker were opened by
    [Rewards](../../../financial-theory/instruments/transaction-types/reward.md), they show as one row,
    **N rewards**, with the first and last date and the sums of their figures.

    - Click the row to open it: its lots follow one by one, right under it.
    - Its checkbox selects all its lots, and shows a mixed state when only some are selected.
    - Every lot a Reward opened shows a **Reward** tag beside its date.
    - With **Rewards in lots**, a lot that took in rewards says how many under its date: click it to list them.

## 💰 4. Value / Return Comparison

What are the selected lots worth, and what have they earned since opening? With none selected, the chart covers every
visible lot.

- **Value**: **Residual value**, **Sale proceeds** and **Cumulative income** stacked up to the
  **Comprehensive value**, against the **Opening value**.
- **Return**: the result since opening, in money (**Abs**) or percent (**%**): an **Aggregate return**, plus a line
  per lot when you compare several.

!!! example "Comprehensive value"

    A lot opened at 1,000 €. You sold half for 600 €, received 30 € of dividends, and the rest is worth 550 €. Its
    **Comprehensive value** is 1,180 €: the lots gained 180 €.

??? info "Dashed lines and flat starts"

    - **A dashed line** in **Value** means a lot's current value is estimated at cost: its asset has no price at all.
    - **A flat start**: until the asset's first price (market price, purchase or sale, or the cost of a transfer that
      brought it in), a lot is valued at what it cost you. A day whose price has no exchange rate is left out.

## 🧾 5. Lot Detail

The whole story of one lot. Open it with **View lot detail** (⋮) or by clicking its **Custody** cell.

- **Summary**: opening and current value, proceeds, **Market P&L**, **FIFO P&L** (**LIFO P&L** in
  [LIFO](lots.md)), **Total P&L** and **Total return**; **Asset income** and **Cash yield** when the lot received income.
- **Net breakdown**: the total P&L minus the fees and taxes allocated to the lot.
- **Current Custody** and **History**: where the lot is now, and every event since its opening. A transfer between two
  of your brokers reads as two rows, *A → In transit* and *In transit → B*.

**Go to transaction** opens the transaction of the History row you picked, by default the opening one. Quantities are
the broker's full holdings, as the ⓘ beside them says.

??? info "A transfer with a broker outside the panel"

    It counts as units coming in or going out. Units received open a new lot on the day they arrive, at the cost the
    transfer carries. Units sent close their lots on the day they leave, at that day's market price, so the gain they
    made counts as realised here.

    The History labels these moves **TRANSFER+** and **TRANSFER-**. To follow the original lots through the move, open
    the panel with both brokers (no broker filter on the Dashboard).

---

## 🔗 Related

- 🔬 **[Lots Analysis](lots.md)** — open the panel, FIFO or LIFO, the warnings
