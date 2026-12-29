# 🪜 Reading Rates in Bulk

Calculations ask for thousands of rates at once. Two functions of `backend/app/services/fx/conversion.py` serve them
from the same read: `convert_bulk()`, which loads only the rows a batch can use, and `unit_rate_steps()`, which
answers one unit's rate as steps instead of one item per day.

## 🪟 Loading only the usable rate window {: #convert-bulk-window }

`convert_bulk()` reads only the rows the batch can use:

- for each pair it tracks the earliest (`min_date`) and latest (`max_date`) requested dates;
- it loads the rows from the **backward-fill anchor**, the last rate on or before `min_date` (a `MAX(date)` scalar
  subquery), up to `max_date`. The anchor keeps the unlimited backward fill exact: the earliest item still finds its
  rate, however old;
- it reads only the usable rates: `rate >= 1E-100 AND rate < 1E+14`, the bounds of `usable_fx_rate_bounds()`
  (`backend/app/db/precision.py`), in the anchor subquery as in the window. An unusable row neither anchors the window
  nor is loaded;
- it selects plain columns (`base`, `quote`, `date`, `rate`), not ORM objects;
- each item finds its rate with `bisect_right` over the pair's ascending dates.

One query serves up to `FX_PAIRS_PER_QUERY` (500) pairs; more pairs take several queries, since SQLite refuses an
`OR` of about a thousand terms («Expression tree is too large»). `_first_rate_days_inside()` of the
[fixed-period changes](period-changes.md) reads in the same chunks.

There is no per-row check in Python: any double within those bounds reads back as a rate `storable_fx_rate()` keeps,
and this path is hot. The writers keep to the same upper bound
([What the column keeps](../configuration/storable-rates.md#what-the-column-keeps)), so a rate they accept is never
skipped here.

The read (the anchor, the usable filter, the chunks, the plain columns) is the private helper `_usable_rates()`,
shared with [`unit_rate_steps()`](#unit-rate-steps), so the two never diverge.

## 🪜 One unit's rate as steps {: #unit-rate-steps }

Some callers need one unit of a foreign currency on every day of a long range. Asked of `convert_bulk()`, that is one
item per currency and per day. A rate only changes on the days a row is stored, so `unit_rate_steps(session,
requests)` answers the same values as steps, with far fewer items. Its callers:

| Caller | Reads the steps through |
|:-------|:------------------------|
| [Portfolio engine](../../financial_math/portfolio_engine.md#portfolio-package) (`_preload_fx_rates()`) | `AskedDayRates` (`financial_math/fx_rates.py`): answers on the asked days only |
| [Native cash](../../transactions/wac/native_cash.md#compute-native-cash) (`compute_native_cash()`) | the steps themselves |
| [Lots analysis](../../transactions/lots_analysis_service/fx-conversion.md#fx-conversion) (`FxRateResolver`) | one window per currency of the market price series, kept in `AskedDayRates` |
| Price query (`backend/app/services/assets/observed_prices.py`), [stretch conversion](stretch-conversion.md) | the rate row of each day; for the risk, one window per currency for all its assets |

### 📥 Input and output

`requests` maps `(source, destination)`, two currency codes as stored (either of them may be the stored base), to its
windows `(first_day, last_day)`, both days included. The windows of a pair may touch, overlap or lie apart.

Every pair asked gets an entry, a frozen `UnitRateSteps`: `source`, `destination` and three tuples of one length,
`days`, `values` and `rate_days`. From `days[i]` on, one unit of `source` is worth `values[i]` in `destination`, read
from the stored row of `rate_days[i]`. The entry is empty when the pair has no usable rate for any day of its windows.

### 🪜 The steps of a pair

- The first day of each window, with the rate of the backward-fill anchor (the last usable row on or before it). No
  step when the pair has no usable row by then.
- Every day inside a window that has a usable row of the pair. Two rows with the same rate are two steps, each with
  its own rate date.

Rows between two windows are no steps.

!!! example "Two windows"

    A pair has rows on 1, 5, 9, 11 and 15 March; the windows are 3–7 and 13–17 March. The steps are 3 March (the row
    of 1 March), 5 March, 13 March (the row of 11 March) and 15 March. The row of 9 March lies between the windows
    and is no step.

### 🎯 Reading a step

`at(day)` and `rate_day_at(day)` read the last step on or before `day`, `None` before the first.

On every day of the windows, `at(day)` is exactly the amount `convert_bulk()` gives for
`Currency(code=source, amount=Decimal("1"))` on that day, to the digit and the exponent, and `rate_day_at(day)` is its
rate date; both are `None` where `convert_bulk()` has no rate. It holds because the two functions read and compute
through the same private helpers:

- `_usable_rates()`, the read: the same rows, the same usable filter, the same chunks ([above](#convert-bulk-window));
- `_converted()`, the arithmetic: the amount times the rate when it is in the stored base, divided by it otherwise.

Outside the windows, `at(day)` still reads the last step on or before the day, which is how `NativeCash._rate_at()`
reads its rates. That is not `convert_bulk()`'s answer there: in the example, on 10 March `at()` gives the step of 5
March and `convert_bulk()` the row of 9 March; on 2 March, `None` and the row of 1 March. Which days a value is asked
for stays with the caller.

### 🚫 What it refuses

`ValueError` refuses the whole call, before any read. The engine and the native cash rely on it:

- a pair of one currency: `convert_bulk()` answers it with the amount itself and no rate, dated the day asked, a rate
  date that moves with the day, which no step can express;
- a window whose last day comes before its first.

### 🧪 Tests

`./dev.py test services fx-rate-steps` (`backend/test_scripts/test_services/test_fx_rate_steps.py`, 63 cases,
isolation `pure`) pins the match with an oracle against `convert_bulk()` on every day of every window.
