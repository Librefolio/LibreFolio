# 📅 Fixed-Period Changes {: #fixed-period-changes }

`POST /assets/prices/period-changes` returns the fixed-period changes of the Assets table: 1D, 1W, 1M, 3M, 6M, 1Y, 2Y,
3Y and 5Y, and on request the whole-range change of the Assets cards and of the asset page. `get_period_changes_bulk()`
in `period_changes.py` values the days; the change itself is the house's `fixed_period_changes()`
([Financial Math Layer](../../financial_math/returns.md#fixed-period-changes)).

The endpoint reads the stored history directly, so a 5Y change exists whatever range the page has loaded.

## 📥 The request

A list of `{asset_id, as_of, target_currency?, range_start?}`.

- `as_of` and `range_start` are any calendar day, with no first day; `range_start` is on or before `as_of`, or the
  schema answers 422.
- A period whose reference day falls before 0001-01-01 has no reference: its change is null, shown «—» (`day_before()`,
  `fixed_period_dates()` in `financial_math/returns.py`). So a table anchored in the year 3 still has its 1D.

The route then checks the request with `period_changes_request_refusal()` (`backend/app/schemas/common.py`), before any
read:

- more than `MAX_BULK_ITEMS` (1,000) items get the 422 `bulk_too_many_items` of the
  [price query](price-query.md#bulk-request-limits); exactly 1,000 pass;
- more than `PERIOD_CHANGES_MAX_AS_OF_DAYS` (5) distinct `as_of` days, or as many distinct `range_start` days, get the
  422 `{"code": "period_changes_too_many_days", "message", "field", "max_days", "days"}`, `field` naming the one over
  the limit (`as_of` checked first).

Each `as_of` costs ten grouped queries, each `range_start` one more: the cost follows the distinct days, not the length.

## 📤 The answer

`items[]`, in request order, of `{asset_id, as_of, currency, periods[], range_change, errors[]}`.

- **A period** is `{key, days, change_ratio}`, with `change_ratio = price(as_of) / price(as_of − days) − 1`, a fraction.
  It is null when either price is missing, the earlier one is ≤ 0 or the one on `as_of` is negative. A price of 0 on
  `as_of` (written down to nothing) gives −1, −100 %.
- **`currency`** is the anchor's currency, null when `as_of` has no price.
- **`range_change`** is null unless the item sends a `range_start` ([below](#the-whole-range-change)).
- **`errors`** is deduplicated and capped at ten plus one «… and N more» line.

!!! example "A 1W change"

    The price on `as_of` is 110, the price seven days earlier 100: `change_ratio` is 0.10, shown +10 %.

## 🔍 How a day is valued

- **Price on a day**: the last stored price on or before it, the backward fill of the price query, with no
  [ceiling](price-query.md#price-query-range-ceiling) on `as_of`. One grouped query per valued day serves every asset of
  the request: a `MAX(date) … GROUP BY asset_id` subquery joined back to `PriceHistory`. No series is built.
- **With `target_currency`**: each day's price is converted at that day's rate; one `convert_bulk()` batch serves the
  whole request. A day without a rate is null, with an error.
- **Native**: a day priced in another currency than the anchor is null, with an error.

## 📏 The whole-range change {: #the-whole-range-change }

An item may send `range_start`, the first day of the range the page shows. Its `range_change` is
`{reference_date, change_abs, change_ratio}`, the house's `range_change()`
([Financial Math Layer](../../financial_math/returns.md#fixed-period-changes)).

- **Change**: `change_abs = price(as_of) − reference price`, in the result's `currency`;
  `change_ratio = price(as_of) / reference price − 1`. Both are null when either price is missing, the reference is ≤ 0
  or the price on `as_of` is negative; a price of 0 gives −reference and −1.
- **Reference**: the price on `range_start` (one more day in the grouped `MAX(date)` queries), with
  `reference_date = range_start`. An asset with no price on or before `range_start` takes its first stored price after
  it and up to `as_of`, with that price's date: one more grouped `MIN(date) … GROUP BY asset_id` query per distinct
  `(range_start, as_of)`, for those assets only.
- Either way it is the first point of the series the [price query](price-query.md#price-query-range-ceiling) returns for
  the range. With no price up to `as_of`, every field is null, `reference_date` included.
- **Valuing the reference**: as any other day. With `target_currency` it is converted at its `reference_date`'s rate in
  the same batch; a missing rate, or a native reference in another currency, leaves it null with an error.

The change lives on this endpoint, not on the price query: the Assets page reads its series through a shared cache
(`getAssetPriceStore()`), so a change attached to a series answer would not be the visible range's. When the range ends
today, the asset page shows the live quote as its last value; the change to that quote comes from
[`POST /assets/prices/current`](current-quotes.md#current-quotes-range-change) with the same `range_start`.

## 🖥️ The web app

**The Assets list** calls `fetchAssetPeriodChanges(ids, asOf, rangeStart)` (`frontend/src/lib/utils/periodChanges.ts`).

- One request for every asset of the list, native (no `target_currency`), `as_of` the end of the selected range.
- `range_start` is the first day of the range on screen, as it is (`rangeStartFor()` in
  `frontend/src/lib/utils/rangeChange.ts`); none for a day the backend would refuse (after `as_of`, or not a calendar
  day).
- The cards' Δ reads `range_change` with `assetRangeDelta()`; the browser computes no Δ
  (`computeDerivedPriceState()` returns none).
- Besides its fixed 1D column, the table shows each period whose `days` fit in the range's whole calendar days
  (`visiblePeriodColumns()`).

**Past 1,000 assets** the function hands the assets to `sendBulkBatches(items, () => 0, send)`
(`frontend/src/lib/api/bulkBatches.ts`, [Bulk requests in batches](../../../frontend/state/registries.md#bulk-requests-in-batches)):
consecutive batches of at most `BULK_MAX_ITEMS` (1,000) assets, in order, one after the other. There is no day
estimate: this endpoint has the item cap, not the item-days budget. The answers merge as one, the periods taken from the
first item that has any; a batch that fails rejects the whole call, so the list never shows a partial answer.

**Requests in flight.** A range change during a refresh can put several requests in flight. The list keeps two
`PeriodChangesLedger`s (`periodChanges.ts`) that decide which answer it keeps: one for the period columns, keyed by
`as_of`, one for the cards' Δ, keyed by the whole range.

- Every request is full, for every asset, whatever starts it (first load, range change, refresh, an asset's sync), and
  replaces every request before it: an older answer landing later is dropped.
- The page's `data-busy` (`data-testid="assets-page"`) stays true while the latest request is in flight.
- A failed request keeps the period Δ computed up to the same `as_of` and the cards' Δ of the same range, and drops the
  others. The `catch` of `loadPeriodChanges()` (`frontend/src/routes/(app)/assets/+page.svelte`) logs it to the console
  unless a newer request replaced it.
- The signals' retry and a chart-settings save reload only prices and signals (`fetchPriceSeries()`), never the period
  changes: the Δ do not depend on the signals.

**The asset page** asks it for its price summary: `fetchSeriesRangeDelta()`
(`frontend/src/lib/features/assets/detail/assetDetailRangeChange.ts`) sends one item, `as_of` the range's end,
`range_start` from `rangeStartFor()`, and `target_currency` only when the chart is really converted (display currency
not the asset's, FX pair configured; with the pair missing, the summary shows native prices).

- It asks on load, when the asset, range or display currency changes, and after a refresh.
- The summary shows that Δ when it shows no live price, and the live quote's own beside a live price, never the
  series' (`summaryRangeDelta()`). The browser computes neither.
