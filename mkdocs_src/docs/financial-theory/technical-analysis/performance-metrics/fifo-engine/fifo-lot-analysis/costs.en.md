# 💸 Costs & Net Metrics {: #costs-and-net-metrics }

Asset-linked `FEE` and `TAX` are allocated to lots with a **deterministic operation-matching ladder**, then
subtracted to produce **net** figures alongside the gross ones.

## 🧭 Deterministic cost allocation

```mermaid
flowchart TD
    C["A FEE or TAX of the asset"] --> L{"Linked to a row?"}
    L -->|"to a BUY or SELL"| T["The lots that trade<br>opened or closed"]
    L -->|"to a dividend or interest"| I["The lots that earned<br>the income, pro-rata"]
    L -->|"no"| P["Cost pool of the day:<br>matching ladder below"]
```

A **linked charge** — a fee or a tax you linked to the buy or the sell it was paid for — goes straight to the
lots that trade opened or closed, whatever its date. A commission on the morning buy stays on the morning lot; a
capital-gains tax booked three days after a sale lands on the lots that sale closed.

The link makes the target certain: the charge is never shared with the other operations of its day. A linked charge
whose trade is after the end of the analysis stays unallocated, as an orphan cost with its own notice, until the
trade enters it.

A fee or a tax linked to a **dividend or an interest** — a collection fee, a withholding tax — follows that income.
It is shared among the lots that earned it, the lots open the day before the income, in proportion to their
quantities, exactly as the [income itself](income-allocation.md#income-allocation-across-lots).

- When no lot earned the income, the linked charge stays an orphan cost with it, with its own notice.
- When the income is after the end of the analysis, the charge waits, as for a trade.

!!! example "A dividend and its collection fee"

    A dividend of 50 € with lot A holding 10 units and lot B 30 the day before gives A 12.50 € and B 37.50 €. A 1 €
    collection fee linked to it gives A 0.25 € and B 0.75 €, even when a buy on the same day opened a third lot.

A linked charge never enters the cost basis of the purchase it was paid for. The lot's cost, average price and gross
P&L stay what was bought; the charge is listed among the lot's fees or taxes ($\text{Fees}_i$, $\text{Taxes}_i$ in
[Gross vs net](#gross-vs-net)), so only the net figures change.

A commission of 9 € on a buy of 10 units for 500 € gives a lot that cost 500 € (50 € per unit) and carries 9 € of
fees.

The other charges form a cost pool (same broker, same day, same type, same currency), matched to the first non-empty
target in this order:

| Cost | Matching order |
|------|----------------|
| `FEE` | same-day trades → previous-day trades → open holdings → asset orphan |
| `TAX` | same-day income → same-day trades → previous-day income → previous-day trades → open holdings → asset orphan |

Within a matched trade the cost **crosses to the very lots that trade touched** — a BUY's cost lands on the
lot it opened, a SELL's cost lands on the lots it consumed in the method on screen — so cost attribution never
contradicts the matching itself. Amounts are converted to the target currency and stored as positive magnitudes.

!!! tip "Conservation"

    Per pool, $\sum_i \text{Cost}_i + \text{Orphan} = \text{Convert}(\text{pool}, ccy, D)$. A cost that finds
    no eligible lot (e.g. a fee booked after the position is fully closed) becomes **asset-level orphan cost**
    rather than being dropped or forced onto an unrelated lot.

## ⚖️ Gross vs net

With costs attributed per lot, LibreFolio reports both gross and net performance:

$$
\text{NetTotalPnL}_i = \text{TotalPnL}_i - \text{Fees}_i - \text{Taxes}_i
$$

$$
\text{NetTotalReturn}_i = \frac{\text{NetTotalPnL}_i}{\text{OpeningValue}_i}
$$

where $\text{TotalPnL}_i$ already **includes** income (market P&L + realized P&L + asset income). The per-lot
value-history series instead reports a *capital-only* net P&L, $\text{pnl}_i - \text{Fees}_i - \text{Taxes}_i$,
which **excludes** income — each net line mirrors its own gross counterpart minus costs.

Annualized lot return uses the **net** return, not the gross one:

$$
\mathrm{AnnualizedReturn}_i =
\left(1+\mathrm{NetTotalReturn}_i\right)^{365/d_i}-1
$$

with $d_i$ from opening date to closing date for closed lots, or to the analysis end date for open lots. Windows below 30 days return no annualized value; see [Net Annualized Return](../../portfolio-engine/net-annualized-return.md).

!!! example "Canonical numbers"

    BUY 10×100, SELL 4×120, current price 110, dividend 50, fees 8, taxes 5:
    Gross Total P&L $= 60 + 80 + 50 = 190$; Net Total P&L $= 190 - 13 = 177$; on opening value 1000 that is a
    **19%** gross vs **17.7%** net total return.

Costs with `asset_id = null` are **not** part of this lot-level view — they are portfolio-level and handled
by the [Portfolio Engine](../../portfolio-engine/roi.md). See
[Fee & Tax](../../../../instruments/transaction-types/fee.md) for the instrument-level theory.

