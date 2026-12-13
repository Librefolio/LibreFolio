# 🧬 FIFO Engine — Lot Lifecycle & Matching Model

## 💡 Overview

While [Weighted Average Cost](../weighted-average-cost.md) blends every acquisition of a position into one running average, LibreFolio's FIFO engine keeps track of **individual lots** — one per acquisition batch — through their entire lifecycle: opening, partial closures, transfers between brokers, splits, and eventual full closure.

This page describes the **mechanics** of that engine: how lots are created, matched, and closed. For the **metrics** derived from this engine (Open/Total Return, qbq scaling, income allocation, a worked example), see [FIFO Lot Analysis](fifo-lot-analysis/index.md).

The FIFO engine is price-feed-independent. It replays quantities, lots, fragments, transfers, and realized closures. Current valuation tiers live outside it: [Price Resolution](../portfolio-engine/price-resolution.md) and `LotsAnalysisService` supply reference/current marks and estimated-at-cost behavior.

!!! info "Two engines, two questions"

    [Portfolio Engine](../portfolio-engine/index.md) (WAC-based) answers: _"What is my blended cost basis for this position?"_

    FIFO Engine answers a structurally different question: _"Which specific batch of units am I selling, and how did that exact batch perform?"_

---

## 🧱 What is a Lot?

A **lot** is one economic acquisition batch for one asset: a single BUY, the open remainder of an inventory adjustment, or a transfer-in that preserves its original cost basis. A lot keeps its own identity for its entire life, even as it moves between brokers or splits into pieces.

| Property | Meaning |
|----------|---------|
| Direction | `LONG` (bought first) or `SHORT` (sold first, only where the broker allows shorting) |
| Opening date & broker | Where and when the lot came into existence |
| Original quantity & cost | Fixed at opening, later rescaled only by splits — never by transfers |
| Open quantity | How much of the lot has **not** yet been matched by an opposite transaction |
| Custody | Which broker (or brokers, over time) currently holds the open quantity |
| Reference price | `reference_unit_price` plus `reference_price_source` (`exact`, `fallback`, `unavailable`) for open-return comparisons |

---

## 🔁 Lot Lifecycle States

| State | Meaning |
|-------|---------|
| **OPEN** | Nothing has been matched yet — the full original quantity is still held |
| **PARTIALLY_CLOSED** | Some, but not all, of the lot has been matched by later opposite transactions |
| **CLOSED** | The entire lot has been matched — nothing remains open |

```mermaid
stateDiagram-v2
    direction LR
    [*] --> OPEN
    OPEN --> PARTIALLY_CLOSED: part matched
    OPEN --> CLOSED: all matched
    PARTIALLY_CLOSED --> CLOSED: the rest matched
    CLOSED --> [*]
```

A lot moves OPEN → PARTIALLY_CLOSED → CLOSED strictly forward in time as matching consumes it; it never reopens. Independently of this lifecycle, a lot can also be tagged:

- **IN_TRANSIT** — part of its open quantity is currently mid-transfer between brokers
- **DISTRIBUTED** — its open quantity is currently split across more than one custody location at once
- **DEGRADED** — a data-quality issue was recorded against this specific lot (see [Data Quality](#data-quality-best-effort-not-all-or-nothing) below)

---

## 📅 Chronological Event Processing

LibreFolio replays every transaction for an asset **in chronological order**, classifying each into one event kind:

| Event | Effect |
|-------|--------|
| BUY | First closes any open SHORT lots on that broker; any remainder opens a new LONG lot |
| SELL | Closes open LONG lots in FIFO order on that broker; any remainder opens a new SHORT lot only where the broker allows shorting |
| Adjustment in | Same matching logic as BUY, at the adjustment's per-unit cost basis (zero without one): any remainder opens a new LONG lot at that cost — in the cost basis's currency when it has one |
| Adjustment out | Closes open LONG lots in FIFO order on that broker, like a SELL, at zero: it has no value, so each lot realizes minus the cost of the units it gives up; it never opens a SHORT lot |
| REWARD | Income in kind (units received with no cash): like a BUY at the value of the units on receipt, it opens a lot of its own, dated on receipt |
| REWARD (merged view) | In the MERGED view the received units are not a lot of their own: they are spread over the lots the broker held the day before |
| SPLIT | Rescales quantity and unit cost for every open lot of the asset |
| Transfer (depart / arrive) | Moves custody of a lot's open quantity from one broker to another |

!!! info "Same-day ordering"

    When several events fall on the same date, LibreFolio always processes them in a fixed order — transfer departures, then transfer arrivals, then splits, then merged rewards, then the **inflows** (BUY, REWARD, adjustment in), and last the **outflows** (SELL, adjustment out) — so that same-day transfers and splits always see a consistent custody state. Because every inflow of a day is processed before every outflow, a sale recorded before a purchase of the same day still closes that purchase.

---

## ⛏️ FIFO Matching

When a closing event (a SELL, or the opposite-direction leg of an adjustment) needs to consume a quantity $Q$, LibreFolio matches against the lots open on that same broker, in the order of the **matching method** chosen for the replay: **FIFO** (the default) takes the **oldest still-open lot first**, **LIFO** takes the **most recent** one first. The lots analysis can replay the same history with either method, or with both. For FIFO:

$$
\text{MatchOrder} = \text{sort by } (\text{OpeningDate}, \text{LotId})
$$

In LIFO the same sort is reversed. The engine walks this ordered list, closing quantity from the first lot until $Q$ is fully matched, only moving to the next lot once the current one is exhausted. Realized profit or loss is computed **per matched piece**, using the price carried by the exact lot fragment consumed:

$$
\text{RealizedPnL}_{\text{LONG}} = \text{MatchedQuantity} \times (\text{ClosePrice} - \text{LotUnitCost})
$$

$$
\text{RealizedPnL}_{\text{SHORT}} = \text{MatchedQuantity} \times (\text{LotUnitCost} - \text{ClosePrice})
$$

$\text{ClosePrice}$ is the trade's unit price for a SELL, or for a BUY closing a SHORT lot. An adjustment trades nothing: an incoming one closes at its per-unit **cost basis override**, or at **zero** without one. An outgoing adjustment has no value: it always closes at **zero**, so every lot it consumes realizes minus the cost of those units, whatever cost basis the row holds (see [Outgoing Adjustments](../../../instruments/transaction-types/adjustment.md#outgoing-adjustments)).

This is why two lots of the same asset, bought at different times and prices, can show very different realized results even though they are later matched on the same day at the same price — see the worked example in [FIFO Lot Analysis](fifo-lot-analysis/index.md).

Both formulas take the two prices in the lot's own currency. In the analysis's target currency, each leg of the closure converts at its own date — the lot's cost at the opening date, the closing price, in its own currency, at the closing date — and the realized P&L is their difference (see [Lots in Another Currency](fifo-lot-analysis/lots-in-another-currency.md#lots-in-another-currency)).

---

## ✂️ Splits — Quantity/Price Rescaling

A stock split (or reverse split) with ratio $r$ rescales every **currently open** fragment of every affected lot:

$$
\text{NewQuantity} = \text{Quantity} \times r
\qquad
\text{NewUnitCost} = \frac{\text{UnitCost}}{r}
$$

The economic cost of the position is invariant across a split — only quantity and per-unit cost move, in opposite directions, so $\text{Quantity} \times \text{UnitCost}$ stays constant for every lot.

Reference prices are rescaled with open quantity when splits alter the lot quantity, preserving comparison on the post-split unit axis.

---

## 🚚 Transfers — Custody Movement, Not a Sale

A transfer between brokers is modeled as a **custody change**, never as a disposal:

- **Depart** — LibreFolio extracts the transferred quantity from the source broker in FIFO order. If the transfer takes more than one day to settle, it opens a temporary **in-transit** custody fragment in the meantime.
- **Arrive** — On arrival, the in-transit fragment closes and an equivalent fragment reopens at the destination broker, carrying over the **same quantity and unit cost**.

The lot's identity, opening date, and original cost never change because of a transfer — only *where* it is currently held. No profit or loss is ever realized by a transfer.

This custody history — which broker (or in transit) held a lot's open quantity, and how much, at every point in time — is exactly what powers the **Lot Life & Custody** timeline in the [FIFO Lots Analysis panel](../../../../user/dashboard/positions/lots.md): each bar segment is colored by the custody broker holding it, and its thickness reflects the quantity held during that segment.

---

## ⚠️ Data Quality: Best-Effort, Not All-or-Nothing {: #data-quality-best-effort-not-all-or-nothing }

If the transaction history contains something the engine cannot fully resolve — for example a closing transaction with no matching open lot on that broker, or a transfer whose paired leg is missing — LibreFolio does **not** abort the replay: it records the specific issue, marks the affected lot(s), and continues processing the rest of the history. What the result then shows depends on the kind of issue.

The overall result carries one of three statuses: **complete**, **degraded** or **failed**. Issues that are isolable to a lot or a pool (for example income or costs with no lot to go to, a missing reference price or exchange rate) leave the result **degraded**: charts and tables still render normally for every lot that was **not** affected.

Quantitative issues instead make the whole reconstruction unreliable, so the result is **failed**: a transfer whose paired leg is missing, a closing transaction (a sale or an outgoing adjustment) with no open lot to consume, or a transfer or adjustment that would need a short position. On a failed result no lot figure is shown: the service withholds every lot and answers only the analyses that do not depend on the replay. You may see this reflected as a data-quality banner in the [FIFO Lots Analysis panel](../../../../user/dashboard/positions/lots.md).

---

## 🔗 Related

- 🔬 **[FIFO Lot Analysis](fifo-lot-analysis/index.md)** — Metrics derived from this engine: Open/Total Return per lot, qbq scaling, income allocation, worked example
- 🧭 **[Price Resolution](../portfolio-engine/price-resolution.md)** — Valuation tiers used by the lots service
- ⚙️ **[Portfolio Engine](../portfolio-engine/index.md)** — The complementary aggregate/WAC-based engine, and how the two relate
- 📊 **[Weighted Average Cost](../weighted-average-cost.md)** — Blended, position-level cost basis
- 🧬 **[FIFO Lot Engine (Developer Manual)](../../../../developer/backend/transactions/fifo_lot_engine/index.md)** — Implementation deep-dive: classes, event dispatch, code-level constraints
- 📈 **[Performance Metrics Overview](../index.md)** — All performance metrics at a glance
