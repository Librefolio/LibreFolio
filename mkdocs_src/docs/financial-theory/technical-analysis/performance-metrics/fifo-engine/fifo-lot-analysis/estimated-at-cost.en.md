# 🛟 Estimated-at-Cost {: #estimated-at-cost }

Each day, a lot is valued at the asset's mark from the [unified resolver](../../portfolio-engine/price-resolution.md): a market quote, or the average price of a day's BUY and SELL trades, carried forward.

An adjustment is never a price, with or without a cost basis. The cost of an incoming transfer is one only as an [estimate](../../portfolio-engine/price-resolution.md#transfer-cost-estimate), while the asset has no quote and no other operation on or before that day.

A day with **no price at all** — no market quote, no BUY or SELL and no such estimate on or before it — does **not** fail the analysis. LibreFolio values the still-open portion of a LONG lot at cost that day, the day-by-day rule the Dashboard applies to a holding with no price:

$$
\text{OpenValue}(t) = \text{OpeningValue}\cdot \frac{\text{OpenQuantity}(t)}{\text{OriginalQuantity}}
$$

$$
\text{MarketPnL}(t) = 0
$$

with $\text{OpeningValue}$ the lot's original cost converted at its opening date.

```mermaid
flowchart LR
    F["First transaction<br>of the analysis"] --> C["Days valued at cost:<br>MarketPnL = 0"]
    C --> P["First price: quote, BUY, SELL<br>or transfer cost estimate"]
    P --> M["Valued at the price,<br>carried forward"]
```

The choice is made day by day, with no look-ahead. A price, once observed, is carried forward, so the days at cost all come before the asset's first price.

They run from the first transaction of the analysis to the day before that first price, or to the end date when the asset has none; there are none when the asset already has a price on the day of the first transaction.

---

## 🗂️ The Cases

- **Before the first price.** A lot opened before the asset's first price — by an adjustment, for example — is valued at cost from its opening to the day before that price, even when the asset is priced later. Its value line stays flat at cost, with no market gain or loss, then follows the price.
- **No price at all.** An asset with no quote, BUY, SELL or transfer cost estimate up to the end date — one held only through adjustments, or through transfers without a cost basis — is valued at cost on every day. The lot summary reports `value_source = ESTIMATED_AT_COST`.
- **A price by the end date.** With a price on or before the end date, the summary values the lot at that price instead: `value_source = MARKET_PRICE`, the label of any mark, quote, trade or transfer cost estimate.
- **Transfers with a cost basis only.** An asset that arrived only by such transfers has no day at cost: from its first transfer it is valued at that cost, converted at each day's exchange rate, and the price series have a point for it, flagged as estimated.
- **A price without a rate.** A day whose mark has no exchange rate into the target currency is not valued at cost: a still-open lot has no value that day, and on the end date the lot summary has no value and no `value_source`.
- **An adjustment without a cost basis.** An adjustment with no cost, such as a gift or a spin-off, opens a zero-cost lot, worth 0 on the days valued at cost until a price arrives. The Dashboard's average cost treats that cost as unknown instead, and leaves the holding unvalued.

??? info "Where a zero-cost lot comes from"

    A positive [adjustment](../../../../instruments/transaction-types/adjustment.md) can be saved without a cost basis only while it is linked to a split, and then opens no lot. A zero-cost lot therefore comes from a row an earlier version saved, or from one whose split event was later changed to a price adjustment.

---

## 👁️ What the Lot Shows on Those Days

- the lot still shows residual value
- already realized proceeds still remain visible
- allocated dividends or interest still remain visible
- **unrealized volatility is temporarily understated**
- `market_pnl = 0`, and no Open Return: there is no market price to compare with the reference
- no ROI or TWRR in the lots performance history, which reads only days with a price

!!! info "Interpretation"

    Estimated-at-cost is a conservative operational fallback. It means: _"We know what you paid, but we do not currently know what the market would pay."_

The data-quality warning `CURRENT_PRICE_ASSUMED_AT_COST` — *"No market price available between {date_from} and {date_to} — open value estimated at cost, market P&L excluded"* — names exactly those days. It is raised whenever such days exist and the lot summary or the value, return, price or performance history is requested.
