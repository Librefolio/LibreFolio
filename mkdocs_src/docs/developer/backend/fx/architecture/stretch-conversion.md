# 🧩 Converting Once for Each Stretch {: #convert-by-stretch }

A rate row stays in force until the next one is stored, so the days of a long range between two rows convert the same
amount under the same rate. `convert_by_stretch()` (`backend/app/services/fx/stretch_conversion.py`) uses this: it
answers a list exactly as `convert_bulk(session, conversions, raise_on_error=False)` does (same results to the digit,
same errors), but converts each distinct (amount as printed, pair, rate row) once.

## 🔀 How it works

```mermaid
flowchart LR
    I["conversions<br/>(Currency, to, day)"] --> K{"item"}
    K -- "same currency" --> A["answered:<br/>amount, dated as asked"]
    K -- "no rate on or before day" --> E["answered: own error<br/>'Conversion N: No FX rate found…'"]
    K -- "rate row R" --> G["group (amount, pair, R)"]
    G -- "first day of each group" --> C["convert = convert_bulk"]
    C --> X["copied to every day of the group<br/>backward-fill flag: rate date before day"]
```

- **The rate row** of each day comes from [`unit_rate_steps()`](rate-reads.md#unit-rate-steps), which reads the same
  usable rows as `convert_bulk()`.
- **Per item, as in `convert_bulk()`:** an identity (the amount, dated as asked, no backward fill); a day with no
  usable rate (its own error, numbered by its position in the list, never asked of `convert`); the backward-fill flag
  (`rate date < day`).
- **The amount counts as printed.** `Decimal("1.0")` and `Decimal("1")` convert to different exponents, so they are
  different groups.
- **A failure of `convert`** for a group fails each of its days, each error numbered by its own item.
- **The seams** are the keyword arguments `convert` (default `convert_bulk`) and `steps` (default `unit_rate_steps`),
  so a test can stand in for either read.
- **`unit_rates`**, when given, is filled with the unit rate of each item that converted, by its position: the day's
  step, the stored rate on a direct pair and one over it on an inverse one. A reader that wants a conversion's rate
  reads it here, since `to / from` is a rounded quotient and differs at the last digit.

!!! example "A year of daily items"

    The convert endpoint asks 1,000 USD in EUR on each of 365 days, and EUR/USD has a row on each of 260 weekdays.
    A weekend day falls under Friday's row, so `convert` receives 260 items instead of 365, and the 105 others copy
    their Friday's answer with the backward-fill flag set.

## 📍 Who calls it

`POST /api/v1/fx/currencies/convert` (`convert_currency_bulk()` in `backend/app/api/v1/fx/currencies.py`) calls it for
its daily and signal blocks: the expansion into one item per day is unchanged while `convert_bulk()` receives fewer
items.

The [price query](../../assets/architecture/price-query.md#price-query-observation) applies the same idea to a price series
through `backend/app/services/assets/observed_prices.py`, which asks `convert_bulk()` itself for each (price row, rate
row) pair.

Measured on a 10-year USD asset asked in EUR (3,650 points, rates on every weekday): 2,608 conversions instead of
3,650 with identical points, in the same time (0.26 s against 0.25 s). It saves conversions, not time.

## 🧪 Tests

`./dev.py test services fx-stretch-conversion` (`backend/test_scripts/test_services/test_fx_stretch_conversion.py`,
isolation `pure`): item-for-item parity with `convert_bulk()` (direct, inverse, identity, no rate, gap, amount
exponent), `convert` handed stretches and not days, and the handler answering what it answered with every day
converted, signals and samples included.
