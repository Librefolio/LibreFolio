# 🧮 Return per Lot

Two returns per lot: **Open Return**, the price move alone, and **Total Return**, everything the lot earned. Both read the price on the quote axis of the asset, which `qbq` scaling sets.

## 🧮 Open Return per Lot

**Open Return** isolates the **price-only** move of a lot relative to its opening reference price.

$$
\text{RelativeReturn} = \frac{\text{MarketPrice}}{\text{ReferenceUnitPrice}} - 1
$$

$\text{MarketPrice}$ is the asset's mark from the [unified resolver](../../portfolio-engine/price-resolution.md): on the end date for the lot summary, on each day for the return history. The reference depends on what opened the lot:

- **A trade** — a BUY, or a SELL that opens a short lot: the lot's own unit price, even when the asset has a market quote that day. A trade is a price.
- **An adjustment** — an opening position, a succession, a transfer from an untracked broker: its cost basis is a cost, not a price, so the reference is the asset's mark on the opening day. That is the price of the last day on or before it that has one, carried forward: its market quote or, without a quote, the average price of its BUY and SELL trades, never an adjustment.
- **A transfer as the first price** — for an asset with nothing else yet, the cost of an incoming transfer is such a price too, as an [estimate](../../portfolio-engine/price-resolution.md#transfer-cost-estimate). A transfer from a broker outside the scope, on an asset with no quote and no other operation on or before its day, gets its own cost as its reference, flagged as a fallback (`REFERENCE_PRICE_FALLBACK`).
- **An adjustment before any price** — no quote, BUY, SELL or transfer cost estimate on or before its opening day: the lot's own unit price, its per-unit cost basis. Without a cost basis that price is zero, and the lot has no Open Return.

`reference_price_source` is `exact` for a market quote of the opening day itself and for the lot's own price, and `fallback` for a quote carried from an earlier day or a price derived from trades. The data-quality banner reports such a fallback (`REFERENCE_PRICE_FALLBACK`), and an adjustment with no price on or before its opening day (`REFERENCE_PRICE_UNAVAILABLE`).

Each price converts into the target currency at the rate of its own day: $\text{MarketPrice}$ at the rate of the day it values, the reference at the rate of the opening date, even when it was carried from an earlier quote or trade.

For a price in another currency than the target, Open Return therefore includes the exchange-rate move since the opening.

This metric excludes dividends, interest, and realized sale proceeds. It answers: _"How much has market price moved since this lot was opened?"_

!!! example "A lot received by succession"

    An asset is quoted at 50 on 7 March and bought at 52 on 9 March, with no quote since. A lot received by succession on 10 March has a reference of **52**: the BUY is the asset's most recent price on or before that day, carried forward.

    Its `reference_price_source` is `fallback`, since 52 is not a quote of 10 March; a quote on 10 March itself would be the reference, with `exact`.

!!! tip "The lot's own price, on the quote axis"

    When the reference is the lot's own price, LibreFolio scales it to the asset's quote convention. This avoids misleading percentage returns on instruments quoted per 100 nominal units. A mark from the resolver is already on that axis.

    The reference is then $\text{OpeningUnitPrice}\times qbq$. For `qbq = 100`, a bond bought at `0.992` compares against the market quote axis as `99.20`, not `0.992`.

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-wac-chart" alt="WAC / Market Price chart — one bubble per lot, colored by opening broker, sized by opening value, plotted against the market price line">
</div>

Each bubble is a lot, plotted against the market price line: its colour marks the broker where the lot was opened, its size the lot's opening value. A lot whose current value is [estimated at cost](estimated-at-cost.md#estimated-at-cost) has a dashed outline.

---

## 💰 Total Return per Lot

**Total Return** is broader than Open Return. It includes the lot's remaining market value, any sale proceeds already realized from that lot — an outgoing adjustment adds none, having no value — and any allocated income received while the lot was held.

LibreFolio's lot math uses these exact building blocks:

$$
\text{OpeningValue} = \text{OriginalCost}
$$

$$
\text{Proceeds}(t) = \sum \text{Closure Proceeds} \text{ up to } t
$$

$$
\text{TotalValue}(t) = \text{OpenValue}(t) + \text{Proceeds}(t)
$$

$$
\text{PnL}(t) = \text{TotalValue}(t) - \text{OriginalCost}
$$

$$
\text{MarketPnL} = \text{PnL} - \text{RealizedPnL}
$$

$$
\text{RealizedPnL} = \sum \text{Closure Realized PnL}
$$

$$
\text{AssetIncome} = \sum_t \text{Income}_i(t)
$$

$$
\text{TotalPnL} = \text{MarketPnL} + \text{RealizedPnL} + \text{AssetIncome}
$$

Every amount is in the analysis's target currency. For a lot bought or sold in another currency, each closure converts its two legs at their own dates — see [Lots in Another Currency](lots-in-another-currency.md#lots-in-another-currency).

For the scalar lot summary, the return percentage is:

$$
\text{TotalReturn} = \frac{\text{TotalPnL}}{\text{OpeningValue}}
$$

For return history through time, LibreFolio uses:

$$
\text{TotalReturn}(t) = \frac{\text{TotalValue}(t) + \text{Income}(t)}{\text{OriginalCost}} - 1
$$

This answers: _"What is full economic return of this lot, including both price movement and cash yield?"_

<div class="screenshot-container">
    <img class="gallery-img" data-category="dashboard" data-name="fifo-lots-comparison-chart-return" alt="Value / Return comparison chart in Return mode — percentage return per lot from each lot's own opening date">
</div>

The **Value / Return** comparison chart, switched to **Return** mode, plots exactly this percentage — one line per lot, each measured from its own opening date, over the currently selected lot set.

## ⚙️ qbq Scaling

Some instruments are quoted **per base quantity**, not per single unit. LibreFolio calls this base quantity `qbq` (`quote_base_quantity`).

- For most stocks, `qbq = 1`
- For many bonds, `qbq = 100`

The exact valuation rule is:

$$
\text{HoldingValue}(qty, price, qbq) = \left(\frac{qty}{qbq}\right)\cdot price
$$

$$
\text{OpenValue}(t) = \left(\frac{\text{OpenQuantity}(t)}{qbq}\right)\cdot \text{MarketPrice}(t)
$$

!!! warning "qbq scaling matters"

    Suppose a bond has face quantity 1,000 and is quoted at **101.50 per 100 nominal**.

    - `qbq = 100`
    - lot quantity = `1,000`
    - market value = `(1,000 / 100) × 101.50 = 1,015.00`

    If you compare `101.50` directly with a per-single-unit cost basis such as `0.992`, you get nonsense because the two numbers live on different scales.

    The correct comparison rescales the lot cost onto the market quote axis:

    $$
    0.992 \times 100 = 99.20
    $$

    So the meaningful price comparison is **101.50 vs 99.20**, not **101.50 vs 0.992**.

Without this scaling, bond returns and valuations can be off by orders of magnitude.

