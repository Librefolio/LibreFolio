# 📅 Fixed-Period Changes {: #fixed-period-changes }

`POST /api/v1/fx/currencies/period-changes` returns the fixed-period changes of the FX table, 1D, 1W, 1M, 3M, 6M,
1Y, 2Y, 3Y and 5Y, and the whole-range Δ of the FX pages. `get_fx_period_changes_bulk()` in
`backend/app/services/fx/period_changes.py` values the days; the change itself is the house's
`fixed_period_changes()` ([Financial Math Layer](../../financial_math/returns.md#fixed-period-changes)).

## 📥 The request

A list of `{base, quote, as_of, range_start?}`.

- **The schema** answers 422 when `base` and `quote` are the same, or when `range_start` is after `as_of`. `as_of`
  and `range_start` are any day of the calendar, with no first day. A period whose reference day falls before
  0001-01-01 has none: its change is null (`day_before()` in `financial_math/returns.py`).
- **The route** then checks the request with `period_changes_request_refusal()` (`backend/app/schemas/common.py`),
  before any conversion:
    - more than `MAX_BULK_ITEMS` (1,000) pairs get the 422 `{"code": "bulk_too_many_items", "message", "max_items",
      "items"}` of the [convert endpoint](conversion.md#convert-request-limits); exactly 1,000 pass;
    - more than `PERIOD_CHANGES_MAX_AS_OF_DAYS` (5) distinct `as_of` days, or as many distinct `range_start` days,
      get the 422 `{"code": "period_changes_too_many_days", "message", "field", "max_days", "days"}`, `field` naming
      the one over the limit (`as_of` checked first).

## 📊 The fixed periods

- **Rate on a day**: the conversion of 1 `base` into `quote` on that day by `convert_bulk()`, with its unlimited
  backward fill. It is the rate `POST /api/v1/fx/currencies/convert` returns for that day, up to that endpoint's
  [ceiling](conversion.md#convert-range-ceiling): `as_of` has none. One `convert_bulk()` batch serves every pair and
  day of the request.
- **Response**: `items[]`, in request order, of `{base, quote, as_of, periods[], range_change, errors[]}`. Each period
  is `{key, days, change_ratio, inverse_change_ratio}`. `range_change` is null unless the item sends a `range_start`.
- **`change_ratio`**: `rate(as_of) / rate(as_of − days) − 1`, the pair as asked (quote per base).
- **`inverse_change_ratio`**: `rate(as_of − days) / rate(as_of) − 1`, the change of the inverted pair (base per
  quote).

Both are fractions, null when either rate is missing. A day without a rate adds *No B/Q rate on or before D* to
`errors`. A rate is never 0 here: the API keeps rates > 0, and `convert_bulk()` skips a stored rate below its
[usable bound](rate-reads.md#convert-bulk-window), so the house's −100 % for a value written down to 0 never reaches
an FX pair.

!!! example "EUR/USD over 1M"

    `rate(as_of)` = 1.10 and `rate(as_of − 30)` = 1.00. `change_ratio` = 1.10 / 1.00 − 1 = 0.10 (+10 %);
    `inverse_change_ratio` = 1.00 / 1.10 − 1 ≈ −0.0909 (−9.09 %), the change of USD/EUR.

## 📏 The whole-range change

An item may send `range_start`, the first day of the range the page shows, for the whole-range Δ Abs and Δ % of the
FX pages.

- **`range_change`**: `{reference_date, change_abs, change_ratio, inverse_change_abs, inverse_change_ratio}`, the
  house's `range_change()` ([Financial Math Layer](../../financial_math/returns.md#fixed-period-changes)), with `reference`
  the reference rate. The pair as asked: `change_abs = rate(as_of) − reference`, `change_ratio = rate(as_of) /
  reference − 1`. The inverted pair: `inverse_change_abs = 1 / rate(as_of) − 1 / reference`,
  `inverse_change_ratio = reference / rate(as_of) − 1`. All four are null when either rate is missing.
- **Reference**: the rate on `range_start`, one more item in the same `convert_bulk()` batch, with its unlimited
  backward fill, and `reference_date = range_start`. The anchor is the rate on `as_of`, as for the periods.
- **No rate on or before `range_start`**: the pair takes its first stored rate inside the range, after `range_start`
  and up to `as_of`, converted on its own day, with that day as `reference_date`. Either way the reference is the
  first point of the series the convert endpoint returns for the range, which drops the days without a rate.
- **No rate up to `as_of`**: a `range_change` with every field null, `reference_date` included. A missing reference
  adds nothing to `errors`.

The day of a first rate inside the range comes from one query per distinct `(range_start, as_of)` window, for those
pairs only (`_first_rate_days_inside()`): `MIN(FxRate.date) … GROUP BY base, quote` over the pairs as `fx_rates`
stores them, within the usable bounds. A second `convert_bulk()` batch then reads those days' rates.

The change is on this endpoint, not on the convert endpoint: the FX store composes a pair's series from the gaps it
loads separately (`ensureFxRangeLoaded()`), so a change attached to a series response would not be the visible
range's.

## 🌐 In the web app

`fetchFxPeriodChanges(pairs, asOf, rangeStart)` (`frontend/src/lib/utils/periodChanges.ts`) calls the endpoint.

- **The FX list** sends one request for every configured pair, with `as_of` the end of the selected range, and one
  for a single pair when that pair reloads on its own (its **Reload**, or after its **Sync**: `fetchPairData()`).
  The list's code is in `lib/features/fx/list/fxListPeriodChanges.svelte.ts` (the Δ) and `fxListRates.svelte.ts` (the rates,
  with `fetchPairData()`).
- **The pair page** asks for its one pair on load, on a range change and after a refresh (a sync ends with one).
- **`range_start`** is the first day of the range on screen, as it is (`rangeStartFor()`,
  `frontend/src/lib/utils/rangeChange.ts`), none for a day the backend would refuse (after `as_of`, or not a calendar
  day).
- **Reading.** `fxRangeDeltas()` reads `range_change` both ways. The FX table's Δ Abs and Δ % columns, the FX card's
  Δ % and the pair page's summary show it, from the `inverse_*` fields for a pair shown swapped (⇄); the same holds
  for the periods (`inverse_change_ratio`). The browser computes no change itself.
- **Columns.** Besides its fixed 1D column, the table shows each period whose `days` fit in the range's whole
  calendar days (`visiblePeriodColumns()`).

### 📦 Batches

Past 1,000 configured pairs the request goes in batches: the function hands the pairs to
`sendBulkBatches(items, () => 0, send)` (`frontend/src/lib/api/bulkBatches.ts`,
[Bulk requests in batches](../../../frontend/state/registries.md#bulk-requests-in-batches)). It sends consecutive
batches of at most `BULK_MAX_ITEMS` (1,000) pairs, in the order given, one after the other.

- There is no day estimate: the endpoint has the item cap, not the item-days budget of the
  [conversions](conversion.md#convert-request-limits), and every batch asks up to the same `as_of`.
- The answers merge as if one request had answered, the periods taken from the first item that has any. Up to 1,000
  pairs it is one request.
- All or nothing: a batch that fails rejects the whole call with its own error and nothing is sent after it, so the
  list never shows a partial answer.

### 📒 Which answer the list keeps

Several requests can be in flight at once, a pair's **Sync** during a range change for instance. The list keeps a
`PeriodChangesLedger` (`periodChanges.ts`) that marks each request with the whole range rather than its last day, and
says which answer it keeps:

- A full request, for every pair (the first load, a range change, a refresh), replaces every request before it: an
  older answer that lands later is not kept.
- A single pair's own request (`loadPairPeriodChanges()`, run by `fetchPairData()`) is fresher, for that pair, than a
  full request begun before it, whichever answer lands first. One begun before a newer full request is moot.
- The page's `data-busy` (`data-testid="fx-page"`) stays true while any request whose answer would still be kept is
  in flight, a single pair's included.
- A failed full request keeps the Δ computed up to the same `as_of` (the end of the range) and drops the others; it
  is logged to the browser console, unless a newer full request has replaced it. A failed single-pair request is
  logged and changes nothing.
- The signals' retry, a chart-settings save and swapping a pair (⇄) reload only the rates and signals
  (`fetchAllPairSeries()`; a save, only when it changes the backend signals), never the period changes: the Δ come
  both ways and do not depend on the signals.
