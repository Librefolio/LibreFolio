# 🧮 What the Column Keeps

`fx_rates.rate` has fixed limits. A rate from a provider that the column cannot keep is skipped; a manual rate that
the column cannot keep is refused, with a reason the data editor shows. This page covers the limits, both paths, and
the answer of the manual-rate endpoint.

## 📏 The limits {: #what-the-column-keeps }

`fx_rates.rate` is `RealDecimal(24, 10)` (the DDL says `NUMERIC(24, 10)`): 15 significant digits, every decimal place
within them, and 14 digits before the decimal point (`max_integer_digits()`, precision − scale). The scale limits
nothing.

`storable_fx_rate()` (`backend/app/db/precision.py`) answers the rate as the column keeps it (`truncate_fx_rate()`:
15 significant digits, rounded down), or `None` when the rate:

- is not finite;
- has more than 14 digits before the point;
- is 0, or closer to zero than `1E-100`: a rate is never 0, since its inverse and the conversions divide by it;
- has a truncated value whose double reaches `1E+14` (`float(stored) >= 1E+14`).

The last rule exists because SQLite keeps the rate as a double. A rate within about 0.008 of `1E+14` with more digits
than a double holds, such as `99999999999999.995`, has 14 digits before the point but would be stored as `1E+14`, which
the conversions skip as unusable ([Loading only the usable rate window](../architecture/rate-reads.md#convert-bulk-window)).
`99999999999999.99` stays the double `99999999999999.98` and is kept.

`storable_fx_rate()` counts the digits without a decimal context and never raises: `1E+1000000` and `1E-2000000` are
refused, never an overflow or a zero (see [Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)).
A negative rate is its callers' to refuse.

## ⏭️ A provider's rate the column cannot keep is skipped {: #provider-rates-skipped }

While a provider's answer is read (`_collect_leg_rates()` in `sync.py`), an observation that is not a finite rate
above 0, or whose inverse overflows or underflows to 0, is set aside (`normalize_storable_rate()`). It does not make
every leg of that provider fail.

- A rate `storable_fx_rate()` refuses once normalized is skipped when stored.
- For a chain (`_storable_chain_rates()`), a date whose leg is present but unusable, or whose chain rate the column
  cannot keep (`1E+20`, or below `1E-100`), is skipped.
- A skipped rate is never stored and never fails the pair: its other dates are stored.

One warning per pair and per sync (`_warn_unusable_rates()`), *FX rates skipped: the column cannot keep them*, covers
its skipped rates, the observations of its legs set aside included. It carries `pair`, `provider` (the `CHAIN:…`
source for a chain), `skipped` (the count), `dates` (the earliest ten, ISO) and `limits` (`fx_rate_limits_text()`).
The unwired `ensure_rates_multi_source()` follows the same rules.

## 🚫 A manual rate the column cannot keep is refused {: #manual-rates-refused }

`upsert_rates_bulk()` (`backend/app/services/fx/storage.py`):

1. refuses a base equal to its quote, and a finite rate ≤ 0 (*Rate must be positive*);
2. puts the pair in alphabetical order, inverting the rate when the base comes after the quote;
3. checks the limits on the rate **as stored**, never on the rate typed.

A rate that is not finite, whose inverse overflows (`1 / 1E-1000000`) or underflows to 0 (`1 / 1E+1000027`), or that
`storable_fx_rate()` refuses, raises `FXRateNotStorableError`, a `ValueError`. Its text (`fx_rate_refusal()`) names
the pair in stored order, the date and the limits. Nothing of the call is written. A valid rate is written as
normalized, then truncated at its 15th significant digit, as a sync writes it.

!!! example "A rate judged as stored"

    MMK → KHR `1E-13` is stored as KHR/MMK `1E+13`, which the column keeps: accepted. MMK → KHR `1E-15` becomes
    KHR/MMK `1E+15`, 16 digits before the point: refused, *The rate of KHR/MMK on 2024-01-02 cannot be stored: an
    exchange rate keeps at most 14 digits before the decimal point and 15 significant digits, stays below
    100000000000000 (as the database stores it), and must be above 0*.

## 📝 The manual-rate endpoint {: #manual-rate-endpoint }

`POST /api/v1/fx/currencies/rate` (`upsert_rates_endpoint()`, `backend/app/api/v1/fx/currencies.py`) handles its
items one by one: a refused item is left out while the others are stored (200), and the answer names it.

- **Dates first.** Before handling any item, it checks every `date`: one after `latest_stored_date()` (tomorrow)
  refuses the whole request with a 422 `date_out_of_range`, nothing written
  ([The dates a rate may have](../architecture/storage.md#stored-rate-dates)). An earlier date, before 1900 included,
  passes.
- **Its own inversion** runs inside the item's `try` (`normalize_storable_rate()`). An inverse that overflows is that
  item's error, never a 500; one that underflows to 0 is refused naming the limits, like any rate the column cannot
  keep.
- **The schema** answers 422 to a rate that is not a number (`"abc"`, `true`, `"0x10"`), not finite (the JSON number
  `1E+400`, which JSON parsing turns into `inf`; `NaN`; `"Infinity"`) or ≤ 0 (`gt=0`).
- **`FXUpsertItem.coerce_rate()`** reads a finite float through its shortest decimal text (`0.1` →
  `Decimal("0.1")`) and hands anything else to Pydantic as it came, a non-finite float as its text (`"inf"`), which
  the 422 can echo.

### 🏷️ A refused item is named twice {: #refused-items }

The 200 keeps a sentence in `errors` (*Rate N: …*, N the item's 0-based index) and adds an entry to `rejected`,
`{"index", "date", "reason"}` (`FXRateRejection` in `backend/app/schemas/fx.py`), in request order. `rejected` is
empty when every item is stored.

When every item is refused, the answer is 400 and its `detail` is an object:
`{"code": "fx_rates_refused", "message", "rejected"}`. `message` is *All rates failed:* followed by the `errors`
joined with `"; "`; `rejected` lists every item, as the 200 would.

| `reason` | When | `errors` says |
|:---------|:-----|:--------------|
| `same_currency` | The base is the quote | *Rate N: Base and quote must be different (got EUR)* |
| `rate_not_storable` | A rate the column cannot keep once normalized: `FXRateNotStorableError`, from the endpoint or from `upsert_rates_bulk()` | *Rate N: Validation error:* + `fx_rate_refusal()`'s text |
| `invalid_rate` | Any other `ValueError` of the item | *Rate N: Validation error: …* |
| `internal_error` | An unexpected error, logged (*FX rate upsert failed*), never echoed | *Rate N: Failed: internal error* |

The web app's FX data editor counts only the `results` as saved and names the refused dates (up to five, then a count)
with their reasons: in a warning after a 200, in its error banner and toast after the 400
(`frontend/src/lib/api/writeRefusal.ts`).
