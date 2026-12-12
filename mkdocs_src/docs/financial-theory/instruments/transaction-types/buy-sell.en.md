# ![](../../../static/icons/transactions/buy.png){: width="32" style="vertical-align: middle;" } Buy & Sell ![](../../../static/icons/transactions/sell.png){: width="32" style="vertical-align: middle;" }

<div class="lf-screenshot-carousel" data-carousel="buy-sell" data-carousel-interval="4000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="transactions" data-name="form-modal" data-title='<img src="/LibreFolio/static/icons/transactions/buy.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> BUY' alt="Buy">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="transactions" data-name="form-modal-sell" data-title='<img src="/LibreFolio/static/icons/transactions/sell.png" style="width:24px; vertical-align:-5px; margin-right:6px;"> SELL' alt="Sell">
</div>

The most fundamental transaction types: **buying** increases your holdings and decreases cash; **selling** does the reverse and realizes a profit or loss.

---

## 🔑 Key Properties

| Property | Buy | Sell |
|----------|-----|------|
| **Code** | `BUY` | `SELL` |
| **Cash effect** | ⬇️ Decreases | ⬆️ Increases |
| **Asset effect** | ⬆️ Increases holdings | ⬇️ Decreases holdings |
| **Tax event** | No | Yes (realizes gain/loss) |

---

## 📊 How It Works

### 🛒 Buy

When you buy an asset, a **lot** is created with:

- **Date**: When the purchase occurred
- **Quantity**: Number of shares/units bought
- **Unit price**: The price of the lot, the trade's amount divided by its quantity (fees are not included)

A BUY stores only a **quantity** and an **amount**; the unit price is just a convenient way of typing the amount. The two follow one convention, the market quote's:

$$
\text{amount} = \frac{\text{quantity}}{\text{quote base quantity}} \times \text{unit price}
$$

A bond quoted per 100 is therefore not simply `quantity × unit_price`. The calculated value is rounded half-even to the scale of the column that keeps it (6 decimals for the amount, 12 for the price).

**Fees** are not part of the buy or of the lot. A commission is a separate `FEE` transaction: you can link it to the trade, otherwise LibreFolio matches it (same-day trades, then previous-day trades, then holdings, else it stays orphan). The FIFO engine then allocates it to the lots as *allocated fees*, reported separately from the lot's price.

### 💰 Sell

When you sell, LibreFolio matches the sale against existing lots using **FIFO** (First In, First Out) to determine:

$$
\text{Realized P}\&\text{L} = Q_{matched} \times (P_{sell} - P_{buy})
$$

Fees are **not** subtracted in this figure: they are allocated to the lots and reported separately. For a short position the sign is reversed, and when the buy and sell currencies differ the realized P&L is not computed (it is empty).

<div id="fifo-matching"></div>

!!! info "FIFO Matching"

    LibreFolio computes lot matching at **runtime** — it's not persisted in the database. This allows for flexible what-if analysis and potential future support for other matching methods (LIFO, specific identification).

---

## 🔗 Related

- 📊 **[Weighted Average Cost (WAC)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Average cost per unit across multiple buys
- 🔬 **[FIFO Lot Analysis](../../technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)** — Per-lot drill-down into the FIFO matching introduced above
- 💰 **[Taxation](../../fundamentals/taxation.md)** — Capital gains, matching methods, loss carry-forward
- 📈 **[Returns](../../fundamentals/returns.md)** — Measuring investment performance

