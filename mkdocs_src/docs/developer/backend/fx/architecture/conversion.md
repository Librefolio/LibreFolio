# 🔁 Conversion

`convert_bulk()` (`backend/app/services/fx/conversion.py`) is the one conversion function of the backend. This page
covers how it picks a rate, and the limits of the endpoint that exposes it, `POST /api/v1/fx/currencies/convert`.

## 🔄 How `convert_bulk()` converts {: #conversion-logic }

Its callers pass a list of `(Currency, to_currency, date)` items: the convert endpoint, the portfolio engine and
service, lots analysis, Yield on Cost, asset price queries, the [fixed-period changes](period-changes.md), risk
eligibility and AI Export components. For each item:

1. **Identity.** Same currency in and out: the amount is returned as is, with no lookup.
2. **Stored pair.** The pair is put in alphabetical order, the way rates are stored. The amount is multiplied by the
   rate when converting from the stored base, divided by it otherwise.
3. **Backward fill.** The rate is the latest usable one on or before the requested date, with no time limit. The
   result carries the rate's date and whether backward fill applied; the convert endpoint turns them into
   `backward_fill_info` (`actual_rate_date`, `days_back`).

   The convert endpoint answers `rate` at 15 significant digits, half-even, as every computed value (DF-8): asked the
   other way round, the unit rate is one over the stored one and has 28 digits. The converted amount stays exact. The
   result also carries `inverse_rate`: one over the exact rate, at 15 significant digits (`inverse_rate()` in
   `financial_math/fx_rates.py`), null when `rate` is (the identity). It is the pair read the other way, which the
   frontend shows when a pair is inverted: the frontend never divides a rate, and either answer gives it the same two
   figures (DF-8h-7).
4. **No rate.** When the pair has no usable rate on or before the date, the item fails: `RateNotFoundError` with
   `raise_on_error=True`, or a `None` result plus an error message otherwise (*No FX rate found for B/Q on or before
   D*).

```mermaid
flowchart TD
    I["(amount, to, day)"] --> A{"same<br/>currency?"}
    A -- "yes" --> R1["amount as is"]
    A -- "no" --> B{"usable rate<br/>on or before day?"}
    B -- "yes" --> R2["amount × rate or ÷ rate<br/>+ rate date"]
    B -- "no" --> R3["RateNotFoundError<br/>or None + message"]
```

### ✅ Usable rates

A usable rate is one `fx_rates.rate` can keep ([What the column keeps](../configuration/storable-rates.md)). A row
the column cannot keep is a missing rate for its date: backward-filled from the latest usable rate before it, as a
date without a row would be, or the missing-rate error. A conversion never divides by zero and never returns an
infinite amount.

??? info "Rows an older release wrote"

    A database may hold rows the column cannot keep: an infinite rate, 0, or 20 digits before the decimal point.
    The conversions skip them as above. Read through the model, a stored inf still gives `Decimal('Infinity')` (see
    [Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)); the FX writers never write one.

### 🔗 No triangulation

There is no triangulation at conversion time. A pair that no provider quotes directly gets its rates at sync time
from a multi-step chain route, which stores the composite rate under the pair itself (`source = "CHAIN:…"`): see
[Direct vs. Chain Routes](../configuration/index.md#direct-vs-chain-routes).

## 📏 The convert endpoint's range ceiling {: #convert-range-ceiling }

`POST /api/v1/fx/currencies/convert` (`convert_currency_bulk()`, `backend/app/api/v1/fx/currencies.py`) expands each
conversion's `date_range` into one `convert_bulk()` item per day, both ends included. With signals, a second series of
one-unit items runs from the start of their warm-up to the same end.

- **A `"min"` start** is replaced first by the day of the pair's first usable stored rate
  (`resolve_min_start_ranges()` in `conversion.py`). A pair with no rate, or a first rate after `end`, and an identity
  conversion get the single day `end`.
- **An amount of 0** is converted as one unit, so its results answer 0 with the day's real `rate` instead of dividing
  0 by 0.
- **The end** is cut at tomorrow by the server's calendar (`latest_range_end()` in
  `backend/app/utils/datetime_utils.py`, the helper the [portfolio package](../../financial_math/portfolio_engine.md#portfolio-package)
  also uses): a day of margin for a user whose today is already the server's tomorrow.
- **The start**, the warm-up included, goes back at most `RANGE_SPAN_LIMIT_DAYS` (36,525 days, 100 years) before that
  end (`range_span_floor()`, never before `date.min`; both limits in `backend/app/utils/date_range_limits.py`).

A conversion that starts after the cut asks for nothing: no result, no error, and its signals run on an empty series;
the other conversions are unaffected. The `date_range` of each `signal_results` item (`FXSignalQueryResult`) is the
cut range its signals cover; a conversion that starts after the cut echoes its requested range there, with no points.

Without the ceiling, one conversion from 0001-01-01 to 9999-12-31 would build about 3.65 million items. The ceiling is
the endpoint's: `convert_bulk()` itself, which the other callers use directly, has none.

## 🚦 The convert endpoint's request limits {: #convert-request-limits }

The ceiling bounds each conversion, not how many one request holds: 1,000 conversions of 100 years would build about
36.5 million daily items. So the endpoint also caps each request, as `POST /assets/prices/query` does
([bulk request limits](../../assets/architecture/price-query.md#bulk-request-limits)).

1. **Conversions.** More than `MAX_BULK_ITEMS` (1,000) get a 422 `{"code": "bulk_too_many_items", "message",
   "max_items", "items"}` before any work; exactly 1,000 pass.
2. **Planning.** The handler plans the conversions one by one (cut range, signal plan, warm-up) and counts the daily
   items and the one-unit signal items, warm-up included, that each would build. A conversion that starts after the
   cut counts zero.
3. **Day budget.** At the end of each conversion, a running total over `MAX_BULK_ITEM_DAYS` (1,000,000) gets a 422
   `{"code": "bulk_too_many_days", "message", "max_item_days", "item_days"}`. `item_days` is the count through that
   conversion: a lower bound of the request's total.
4. **Expansion.** Only when the whole request is within the budget are the planned blocks expanded day by day, in
   request order (each conversion's daily items before its signal items), and converted
   ([one conversion per stretch](stretch-conversion.md)).

The day-budget `message` says «this one would build at least N» (`bulk_too_many_days_detail()` with `at_least=True`),
where the price route's says «would build N», since its count is exact. A refused request costs its planning, never
its items. Like the ceiling, the caps are the endpoint's: `convert_bulk()` has none.

The FX list sends its conversions in batches under both caps
([Bulk requests in batches](../../../frontend/state/registries.md#bulk-requests-in-batches)).

!!! example "A request over the day budget"

    A request holds 30 conversions of 100 years each, no signals: about 36,500 days each. After the 28th conversion
    the running total is about 1,022,000, over 1,000,000: the answer is 422 with `item_days` ≈ 1,022,000, and nothing
    is converted.

## 🔗 Related

- 🗜️ **[Sampled conversions](sampling.md)** — fewer results for a chart
- 🪜 **[Reading rates in bulk](rate-reads.md)** — how `convert_bulk()` reads its rows
