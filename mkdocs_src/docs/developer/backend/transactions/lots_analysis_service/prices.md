# 🧭 Unified Price Resolver {: #unified-price-resolver }

`LotsAnalysisService` takes every daily mark from `backend/app/services/financial_math/price_marks.py`, the single daily
mark path. Its full contract — tiers, staleness, the `quote_base_quantity` scale, the "only valuation path" invariant —
is in [Price Resolver](../price_resolver.md).

```python
price_series = build_asset_price_series(
    price_rows=[(row.date, row.close, row.currency) for row in prices],
    transactions=transactions,
    split_linked_tx_ids=set(split_ratios_by_tx_id),
    asset_currency=asset.currency,
    quote_base_quantity=quote_base_quantity,
)
mark = price_series.resolve(current_date)
```

---

## 🧱 What the series is built from {: #what-the-series-is-built-from }

The series is built once, before the engine runs, from:

- the `price_history` rows `_load_prices()` reads: the window and the last quote before it;
- the loaded transactions of the brokers in scope: each `BUY` and `SELL` with an amount is a trade observation;
- the cost of an incoming `TRANSFER`, while the asset has nothing else on or before its day
  ([Transfer cost as an estimate](../price_resolver.md#transfer-cost-estimate)).

It reads the rows as loaded, before the scope's edge is read: a leg from a broker outside the scope is still a
`TRANSFER` there. The series decides three things:

1. **the reference price** of a lot opened by an `ADJUSTMENT_IN`, read by the engine while it replays (see
   [Reference Price](#reference-price));
2. **the days valued at cost**: those with no observation on or before them, up to `at_cost_until` (see
   [Estimated-at-Cost Fallback](estimated-at-cost.md));
3. **the daily valuation**: the two maps below.

---

## 🪜 Resolution tiers

`AssetPriceSeries.resolve()` owns the tiers:

| Tier | `MarkSource` | Meaning |
|------|--------------|---------|
| 1 | `MARKET` | The same day's `price_history.close`. |
| 2 | `TRADE_AVG` | The same day's `BUY` / `SELL` average, or an incoming `TRANSFER`'s cost as an estimate for an asset with nothing else yet. An `ADJUSTMENT` is never an observation, with or without a cost basis. |
| 3 | `CARRIED` | The last observation carried forward, market or trade. |
| 4 | `MISSING` | No observation on or before the day. |

Marks stay in their **native currency** and on the market × `quote_base_quantity` axis. The service converts
`mark.unit_price` at the **valuation date** (`convert_through()`, see [FX Conversion](fx-conversion.md)), so a carried
foreign mark uses the rate of the day it values, not of the day it was observed.

`ResolvedMark.estimated` means **trade origin**, a trade mark carried forward included. A market quote carried forward
is stale (`price_backward_fill`) but not estimated.

**Two maps, one resolver.** Both come from the same series; there is no other valuation path:

- `market_prices[date]`: the mark in the target currency, or `None`. It feeds the lot summaries, the value and return
  histories, the performance NAV and the transfer valuation.
- `estimated_market_prices[date] = (mark in the target currency, mark.estimated)`, only on a day whose mark converts. It
  feeds the two price series: `PRICE_HISTORY` per lot, and `MARKET_PRICE_HISTORY` once a day.

---

## 🎯 Reference Price {: #reference-price }

A lot's reference price is the denominator of its Open Return, `relative_return = market price / reference − 1`. The
engine resolves one only when an `ADJUSTMENT_IN` opens a LONG lot (`_apply_adjustment_in()`). A lot opened by a `BUY` or
a short-opening `SELL` has none and is compared with its own price: a trade is a price.

The service hands the engine `reference_price_lookup(asset_id, opened_at)`, which reads
`price_series.resolve(opened_at)`:

| Mark on the opening day | What the engine stores | Engine issue |
|-------------------------|------------------------|--------------|
| `MARKET`: a quote of that day | `mark.unit_price`, `reference_price_source="exact"` | — |
| `TRADE_AVG`: no quote, that day's `BUY` / `SELL` average | `mark.unit_price`, `"fallback"` | `REFERENCE_PRICE_FALLBACK` |
| `CARRIED`: a quote or a trade mark of an earlier day | `mark.unit_price`, `"fallback"` | `REFERENCE_PRICE_FALLBACK` |
| `MISSING`: no observation on or before that day | `reference_unit_price=None`, `"unavailable"` (the lookup returns `None`) | `REFERENCE_PRICE_UNAVAILABLE` |

**An `ADJUSTMENT` is never an observation.** A lot opened by an opening position, a succession or a transfer from an
untracked broker is compared with the market: the last quote, or a `BUY` / `SELL` more recent than it. It is compared
with its own cost basis only when the asset has no observation on or before its opening day.

A leg from a broker outside the scope, read as an `ADJUSTMENT_IN`, on an asset with no quote and no other operation on
or before its day, is itself that day's observation (its cost, estimated). Its reference is that cost, `"fallback"`,
with `REFERENCE_PRICE_FALLBACK`.

**The banner.** The lots banner groups the issues of one code that name a lot into one message, with a chip per lot. So
the two messages (`dataQuality.referencePriceFallback`, `dataQuality.referencePriceUnavailable`) say how the reference
is chosen, never a price: one price could not stand for every lot. The `reference_price` param of
`REFERENCE_PRICE_FALLBACK` stays in `message_params`, unread by the texts.

### 📐 What the service reads

`opening_reference_price(lot, price_series, quote_base_quantity)` (`financial_math/lots/prices.py`) gives the lot
summary, the return history and `collect_fx_needs()` the reference as `(price, currency, date, source)`:

- a lot with a `reference_unit_price` keeps it, in the currency of the mark it came from
  (`price_series.resolve(lot.opening_date).currency`), dated `lot.opening_date`. It converts at the rate of the day it
  stands for, never at the date of an older observation it was carried from: every amount at the rate of its day;
- any other lot falls back to its own price, `lot.opening_unit_price × quote_base_quantity`, in the lot's currency at
  the opening date, with source `"exact"` (see [qbq Scaling Gotcha](#qbq-scaling-gotcha)).

An `ADJUSTMENT_IN` without a cost basis opens its lot at a unit price of 0, so that lot has no `relative_return`.

`collect_fx_needs()` registers that `(currency, opening date)` for each selected lot when `LOT_SUMMARY` or
`RETURN_HISTORY` is requested. A reference whose rate is missing is `None`, and so is its `reference_price_source`, in
the summary and in the return history, whose point then has no `relative_return`.

---

## ⚠️ qbq Scaling Gotcha {: #qbq-scaling-gotcha }

!!! warning "Two price scales coexist"

    `price_history.close` is quoted **per `quote_base_quantity`**. `opening_unit_price`, closure unit prices and WAC
    values are **per single unit**.

    For bonds, comparing the raw `opening_unit_price` with the raw market price mixes two scales and gives huge fake
    returns and P&L: a bond can trade near `100` while its `opening_unit_price` is near `1`, cost divided by nominal
    quantity.

The analysis puts both on one axis in two places:

- **Valuation.** `lot_summary_figures()` (`financial_math/lots/summary.py`) and the functions
  `build_value_history()` and `build_return_history()`
  (`financial_math/lots/histories.py`, as `build_performance_history()`) call `compute_holding_value(..., quote_base_quantity)`, so
  `open_value = (qty / qbq) * price`.
- **Reference-price fallback.** `opening_reference_price()` (`financial_math/lots/prices.py`) multiplies
  `lot.opening_unit_price * quote_base_quantity` when the lot has no market reference: opened by a `BUY` or a
  short-opening `SELL`, or by an `ADJUSTMENT_IN` with no observation on or before its opening date.

```python
scale = quote_base_quantity if quote_base_quantity > 0 else 1
return lot.opening_unit_price * scale, lot.currency, lot.opening_date, "exact"
```

That multiplication is **only** for the lot's own price. Resolver marks — market quotes, and trade prices already
lifted by `build_asset_price_series()` — arrive per `quote_base_quantity` and must **not** be multiplied again.

!!! example "A bond with `quote_base_quantity = 100`"

    Bought 1,000 nominal for 980.00: `opening_unit_price` is 0.98. The market quotes 99.00 per 100. The fallback
    reference is 0.98 × 100 = 98.00, so `relative_return` = 99 / 98 − 1 ≈ +1.0 %, not 99 / 0.98 − 1.
