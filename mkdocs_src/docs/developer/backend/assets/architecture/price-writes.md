# ✍️ Price Writes

`bulk_upsert_prices()` (`price_store.py`) writes every price: a provider's, from the [sync](sync.md), and a manual one,
from `POST /assets/prices` (`source_plugin_key="MANUAL"`, the default). A manual call is checked whole before anything
is written; a provider's call skips the dates it cannot keep and writes the others.

| Check | Manual call | Provider call |
|---|---|---|
| A field's sign or format | 422 on the field ([merge](#price-write-merge)) | Day set aside by the sync ([Provider days set aside](sync.md#discarded-provider-days)) |
| Digits, or a value not finite | Whole call refused, 400 ([values](#values-no-column-keeps)) | Date skipped, `value_not_storable` |
| A date after tomorrow | Whole call refused, 422 `date_out_of_range` ([dates](#stored-date-bounds)) | Date skipped, `date_out_of_range` |
| A price in another currency | Whole call refused, 422 `price_currency_mismatch` ([currency](#price-currency-coherence)) | Points discarded by the sync |
| Inconsistent OHLC bounds | Date skipped, `ohlc_inconsistent` ([dates left out](#rejected-price-dates)) | Same, or bounds widened |

A manual call that fails several checks gets the refusal of the first, in the order digits (400), dates, currency.

## 🧩 The field-by-field merge {: #price-write-merge }

`bulk_upsert_prices()` merges each point with the stored row of its date, field by field (`_merge_field()`). For
`open`, `high`, `low` and `volume`:

- `None`, or no field at all, keeps the stored value;
- a number is written;
- `"clear"` (`CLEAR` in `backend/app/schemas/prices.py`) writes NULL.

`close` is always written.

Only a manual write sends `"clear"`. `POST /assets/prices` reads its points as `FAPriceWritePoint` (`FAUpsert.prices`):
`open`, `high`, `low` and `volume` are each a `PriceWriteValue`, tried as `"clear"`, then a number, then `None`
(`union_mode="left_to_right"`, so `"clear"` is never taken for a number).

- **Accepted**: a number of 0 or more; `"clear"`; `null`.
- **Refused with a 422 on the field**: a negative number (`-1` included), a text that is neither `"clear"` nor a number
  (`"d"`, `"Clear"`, `""`), a value that is not finite, a boolean, and a `close` not above 0. The `loc` locates it, e.g.
  `["body", 0, "prices", 0, "open"]`. Nothing of the request is written.
- **No digits**: the digit check below skips `"clear"` (`_price_limit_issue()`).
- **Generated client**: the JSON schema carries `enum: ["clear"]` beside pydantic's `const`, so the client reads
  `z.literal('clear')`. `openapi-zod-client` 1.18.3 ignores `const`; `schemas/signals/` pins its literals the same way.

!!! example "Erasing a High"

    A stored row has open 10, high 12, low 9, close 11. A manual point `{"close": 11.5, "high": "clear"}` writes close
    11.5, high NULL, and keeps open 10 and low 9.

## 🔢 Values no column keeps {: #values-no-column-keeps }

`open`, `high`, `low` and `close` are written through `truncate_priceHistory()` (`backend/app/db/precision.py`):
12 decimal places, then 15 significant digits, both rounded down, as a `RealDecimal(24, 12)` column reads back
([Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)). That truncation serves a provider's
long floats.

Some values fit no truncation: not finite, or more digits before the decimal point than the column has (12 for a
price, 24 for the volume).

- **Provider call**: `_unstorable_provider_point()` drops every date holding such a value before any slice is written.
  A price fails when `storable_price()` cannot keep it (not finite, past 12 digits before the point, or a non-zero close
  truncated to 0); a volume, past 24 digits.
- **What the provider call reports**: it logs a warning, writes the other dates, and names the dropped ones in the
  asset's message (*rejected N date(s) with a value no price column can keep*, the first five with field and value).
  The sync adds it to the item's errors.
- **Kept values**: an open, high, low or volume the merge keeps from a stored row past its column's digits is written as
  NULL (`_kept_price()`, `_kept_volume()`), instead of failing mid-slices.
- **Manual call**: `_reject_prices_over_the_limit()` refuses the whole call before any write when a price exceeds any
  limit (12 digits before the point, 12 decimal places, 15 significant digits) or is not finite, or a volume has more
  than 24 digits before the point. A fractional volume is accepted. The `ValueError` becomes an HTTP 400 naming the
  asset, the maxima and the dates.

## 📅 The last storable date {: #stored-date-bounds }

Every stored date is no later than `latest_stored_date()`: `latest_range_end()`, tomorrow by the server's calendar,
included. There is no first date: 0001-01-01 is stored like any other. The helpers live in
`backend/app/utils/date_range_limits.py`, with `DateOutOfRangeError` and `date_out_of_range_detail()`, the builder of
the 422 `detail`.

- **Manual call**: right after the digit check, `_reject_dates_out_of_range()` refuses the whole call when a date is
  after tomorrow, before any read or write. The 422 is
  `{"code": "date_out_of_range", "message", "params": {"max"}, "items", "count"}`.
    - `message`: *Dates must lie on or before …: N do not* (or *1 does not*).
    - `items`: in request order, each asset with such dates as `{"asset_id", "dates"}`, its first ten dates, at most
      ten assets. `count`: every date refused.
- **Provider call**: dates after tomorrow are dropped before any slice is written. The call logs *Provider prices
  skipped: date out of range*, writes the other dates, and reports *rejected N date(s) after …* (the first five) in the
  asset's message, which the sync adds to the item's errors.

**Why no first date.** A price at 0001-01-01 costs no long walk, because each walk bounds itself:

- the per-day price fill of a full history loads from `FULL_HISTORY_LOAD_START` (1900-01-01, `price_query.py`); an
  older row only seeds the fill ([Item-days](price-query.md#item-days));
- the portfolio walks (engine, lots, positions) read their stored dates as steps;
- a risk range starts no earlier than `range_span_floor()`, 100 years before its end (`bounded_range()` in
  `backend/app/services/risk/scope.py`).

The [FX rate writes](../../fx/architecture/storage.md#stored-rate-dates) keep the same last date, and so do
transactions ([Transaction dates](../../transactions/service/input_limits.md#transaction-dates), code `dateOutOfRange`). The web app's
data editors show these 422s in the interface language, naming the dates refused and the last allowed day
(`common.writeRefusal.dateOutOfRange`, `writeRefusalMessage()` in `frontend/src/lib/api/writeRefusal.ts`).

## 💱 Price currency {: #price-currency-coherence }

A manual call is all or nothing on the currency of its prices. Its third check, `_reject_currency_mismatches()`, runs
after the date check, before any write.

1. It reads the currency of every asset the request names (`SELECT id, currency`, in slices of 500 ids).
2. It checks every item in request order: a point whose currency, when given, is not its asset's is at fault.
3. `PriceCurrencyMismatchError` (a plain `Exception`) becomes a 422
   `{"code": "price_currency_mismatch", "message", "items", "count"}`, built by `price_currency_mismatch_detail()`.

- `message`: *Prices must be in their asset's currency: N are not*.
- `items`: in request order, each item at fault as `{"asset_id", "expected", "found", "dates"}`, at most ten items.
  `expected` is the asset's currency, `found` the currencies given (first seen first), `dates` at most ten dates.
- `count`: every date at fault.

The web app never sends a per-point currency, so only an API client meets this check.

- **Unknown asset**: an item whose asset does not exist is left to the loop, which answers *Asset N not found*, count 0,
  while the others are written.
- **The loop's check stays**: under a provider's key it raises its `ValueError` (the sync drops foreign-currency points
  before). For a manual call it is a safety net for a currency changed between the read and the write.
- **Slice commits**: a database error in the middle of a large upload still leaves the slices already committed.

## 📋 Dates left out {: #rejected-price-dates }

Every date an asset's write leaves out is named in that asset's result, `results[].rejected` (`FAPriceRejection` in
`backend/app/schemas/prices.py`): one `{"date", "reason"}` per date, in date order; an empty list when none is.

- `count` counts only the dates written.
- The English `message` keeps its sentences; the sync copies it into the item's `errors` when it holds *rejected*
  (`_persist_refresh_item()`).
- A manual call meets only `ohlc_inconsistent`: the other two refuse it whole.

| `reason` | The date is left out because | Met by |
|---|---|---|
| `ohlc_inconsistent` | Two real incoming bounds with `low > high` or the close outside `[low, high]`; or, for a manual price, its only real bound on the wrong side of the close (a Low above it, a High below it). The stored row is kept | Manual and provider calls |
| `date_out_of_range` | It lies after tomorrow, the [last storable date](#stored-date-bounds) | Provider calls |
| `value_not_storable` | It holds a value no price column can keep (`_unstorable_provider_point()`) | Provider calls |

### 📐 The OHLC guard

The guard runs in the upsert loop and skips one date, never the call (`price_store.py`, the integrity block of
`bulk_upsert_prices()`).

- A bound sent as `"clear"` is erased (NULL) and is no bound: it is never checked.
- A point that is not refused is widened: when the merged `[low, high]` has both bounds, they grow to include the new
  close, so a close-only update (justETF, Scheduled Investment) does not fail on the bounds of an older flat candle.
  With one merged bound, the row is written as sent.
- A provider's point is refused only for two real inconsistent bounds; a manual one also for a lone bound on the wrong
  side of the close.

The web app's asset data editor sends a row's Low and High with its close, and `"clear"` for an erased cell. A close
typed outside its bounds comes back as `ohlc_inconsistent`; erasing High, Low or both saves the row with those bounds
NULL. The editor counts `count` as saved and names up to five refused dates with their reasons in a warning
(`rejectedMessage()` in `frontend/src/lib/api/writeRefusal.ts`).

!!! example "A close outside its bounds"

    A manual point with close 15, low 9, high 12 is left out as `ohlc_inconsistent`, and the stored row stays. The same
    close with only `"low": 16` is left out too; a provider's point with close 15 over a stored row with low 9, high 12
    is written with high 15.

## 🔗 Related

- 🔄 [Sync Pipeline](sync.md) — the provider side of these writes
- 🌐 [API Endpoints](endpoints.md) — `POST` and `DELETE /api/v1/assets/prices`
