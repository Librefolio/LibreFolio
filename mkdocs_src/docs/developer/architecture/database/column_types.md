# 🔢 Column Types: Decimals, Timestamps, Enums

SQLite has few types of its own. This page says how LibreFolio stores the values SQLite does not model well: exact
decimals, UTC timestamps and enum values.

## 🔢 Decimal Columns {: #decimal-columns }

SQLite keeps the value of a `NUMERIC` column as a double (`REAL`, or `INTEGER` for a whole value) and ignores the
declared precision. So the model's column type decides how a value is read back (`backend/app/db/models/`).

A `RealDecimal` value keeps **every decimal place** it has, within **15 significant digits** (`REAL_SIGNIFICANT_DIGITS`,
trailing zeros not counted). What differs per column is the number of digits before the point:

| Columns | Declared type | Digits before the point |
|---------|---------------|-------------------------|
| `transactions.quantity` | `RealDecimal(22, 10)` | 15 |
| `transactions.amount` | `RealDecimal(18, 6)` | 15 |
| `price_history`: `open`, `high`, `low`, `close`, `adjusted_close`; `transactions.cost_basis_override`, a per-unit price | `RealDecimal(24, 12)` | 12 |
| `asset_events.value` | `RealDecimal(18, 6)` | 12 |
| `fx_rates.rate` | `RealDecimal(24, 10)` | 14 |
| `price_history.volume` | `RealDecimal(24, 0)` | 24 |

The declared precision and scale are the SQL declaration only. `max_integer_digits()` (`backend/app/db/precision.py`)
gives 15 for the quantity and the amount, and precision − scale for every other column. The scale limits nothing.

`broker_user_access.share_percentage` is a plain `Numeric(7, 6)`: a fraction from 0 to 1.

### 📖 Reading a value back

SQLAlchemy's plain `Numeric` reads a double through `'%.<scale>f'`, which loses or invents digits:

- at scale 6, `0.12345678` reads `0.123457`;
- at scale 12, `65000.123456` reads `65000.123456000001`;
- at scale 6 with about 11 digits before the point, `123456789012.345` reads `123456789012.345001`.

`RealDecimal` (`backend/app/db/real_decimal.py`) writes the same double and reads back the shortest decimal that
represents it (its `repr`), at most 15 significant digits:

- every decimal place within the 15 digits is kept, whatever the scale: at scale 6, `0.12345678` reads `0.12345678`;
- fewer than 6 decimals → padded to 6 (`READ_MIN_SCALE`): `10` reads `10.000000`, `-100` reads `-100.000000`, a
  whole volume `1234567` reads `1234567.000000`.

All `RealDecimal` columns keep the DDL of their declaration (`NUMERIC(18, 6)`, `NUMERIC(24, 0)`,
`NUMERIC(24, 10) NOT NULL` …): the type changes the read, not the file.

??? info "Older declarations of the same columns"

    `001_initial` declares `NUMERIC(22, 10)` for the quantity and `NUMERIC(24, 12)` for the prices and the cost
    basis. A database created by an earlier `001_initial` keeps `NUMERIC(18, 6)`, on purpose: SQLite ignores the
    declaration, so both read the same. The docstring of `005_release_1_3_0_schema.py` («Not a step») gives the
    reasoning.

### 🛡️ Reads never raise

One row that cannot be read would take down every listing that loads it, for every user. So `RealDecimal`'s read
never raises:

- A stored double that is not finite (±inf) or a value that is no number at all reads `None`, logged once per
  process. The row loads, and can be deleted.
- A finite double of any size reads back exactly, even past its column's digits before the point. Reading such a
  quantity as `None` would erase a position.

On write, a value a double cannot hold, such as `Decimal("1E+400")`, raises `ValueError` (*not finite as a double*)
in `process_bind_param()`, whoever writes it. No ±inf reaches a `RealDecimal` column.

??? info "Data from an earlier version"

    - A database of release 1.2 never enforced the digits before the point, so it may hold a value past them: it
      reads back exactly.
    - An amount stored with more than 15 significant digits (10 or more digits before the point, plus decimals) reads
      rounded at the 15th: at most 0.000005 off with 10 digits before the point, about ten times more for each
      further digit. No new amount has more than 15.
    - A REAL ±inf stored by an older version or by hand reads `None`, not `Decimal('Infinity')`. Nothing cleans it up
      (an external script would, if a real database holds one); the conversions skip a rate stored that way.

### ➕ Never `SUM` in SQL

A `SUM` adds the stored doubles, not the decimals. Sum the values read back in Python, with `financial_math`
(`position_quantities()`, `native_balances()`), as the
[balance queries](../../backend/transactions/service/balances.md#balance-queries) do.

## 🚧 Decimal Input Limits {: #decimal-input-limits }

A value sent in is refused, never rounded, when it has more than 15 significant digits or more digits before the point
than its column takes (a broker file's figures reach this check already rounded to 15 significant digits, below). Its decimal places are not limited. This covers a transaction's quantity, cash amount and
per-unit cost basis (manual, or resolved by a promotion), and a manual price or event value.

`decimal_limit_issue()` (`backend/app/db/precision.py`) answers the first limit failed, with its maximum. Trailing
zeros do not count.

| Code | Limit |
|------|-------|
| `significantDigitsExceeded` | 15 significant digits |
| `integerDigitsExceeded` | The digits before the point; also a value that is not finite, or closer to zero than `1E-100` |

- **Digits before the point** come from `max_integer_digits()`: 15 for `transactions.quantity` and
  `transactions.amount`, as many as a REAL gives back (a thousand billion VND or IDR is a real amount), otherwise
  precision − scale.
- **No decimal context.** The check counts the value's own digits, so nothing rounds, overflows or underflows:
  `1E+60` is refused for its size, and `1E+1000000` and `1E-2000000` are refused, never a 500 or a zero.
- **A manual volume** is checked for its size only (`integer_digits_issue()`): its decimals pass, and read back at 15
  significant digits.

The codes are the transaction batch's. A manual price answers a 400 naming the limits, and an event value
`EVENT_TOO_MANY_DIGITS`. See [Decimal limits](../../backend/transactions/service/input_limits.md#decimal-limits),
[Asset Architecture](../../backend/assets/architecture/index.md) for prices and
[Asset Events](../../backend/assets/events/index.md).

!!! example "A quantity against its limits"

    `0.000000000123456789` has 18 decimal places and 9 significant digits: accepted, and stored whole.
    `1.23456789012345678` has 18 significant digits: refused with `significantDigitsExceeded`, maximum 15.
    `1000000000000000` has one significant digit but 16 digits before the point: refused with
    `integerDigitsExceeded`, maximum 15.

### 🌐 Values from a provider or a computation

A provider's values are truncated instead of refused, then skipped when no truncation makes them fit:

- **Prices.** `truncate_priceHistory()` keeps 15 significant digits, rounded down, and every decimal place within
  them. `storable_price()` skips a price that is not finite, past its column's digits before the point, or closer to
  zero than `1E-100`.
- **Event values.** `storable_value()` truncates the same way, so the value reads back as written. An event whose value
  is not finite, past 12 digits before the point or below `1E-100` is dropped.

A value the code **computes** (a quotient, a product) is rounded instead: `round_computed_value()` rounds it
`ROUND_HALF_EVEN` at its 15th significant digit, and gives back as it is a value that already fits. It serves the BRIM
plugins' derived figures, the WAC and the value of a reward on receipt. The trade amount of the transaction form
(`financial_math/trade_amount.py`) rounds with `round_to_significant()`, the same rule.

!!! example "Truncated, rounded"

    A provider sends a price of `0.00000123456789012345678`: it is stored as `0.00000123456789012345`, the 15
    significant digits cut down. A per-unit cost of `1000 / 3` is computed as `333.333333333333`, rounded half-even
    at the 15th digit.

A **BRIM import** rounds a figure it reads from the file past 15 significant digits to the 15th, half to even, once for
every plugin when the file is parsed, and says so with one `values_rounded` warning; a figure past the digits before the
point is refused at Save All, as for a typed value (see
[Digits of a figure](../patterns/brim_plugin_guide/import_rules.md#decimal-places)).

### 📐 Exponent bound

Before the column limits, an input is bounded by its exponent at the boundary. `check_decimal_exponent()`
(`backend/app/schemas/common.py`) refuses a value whose `Decimal.adjusted()` is outside ±100
(`MAX_DECIMAL_EXPONENT`), a zero included (`0E-999999999`).

- Every `Currency` amount goes through it (`Currency.validate_amount()`).
- Where a request schema reads the value, the answer is a 422.
- In the transaction batch's lenient parse, it is a `value_error` issue on its field (`cash.amount`, no `params`),
  and the batch is not committed.

The same bound is the smallest value a column takes: `decimal_limit_issue()` and `storable_value()` refuse or skip a
non-zero value below `1E-100`, which the API could not hand back. At the large end the columns' digits before the point
(24 at most) decide. The bound only keeps a finite value such as `1E+999999999`, which pydantic accepts, from a
fixed-point expansion (a billion digits on the event loop) or a decimal context's arithmetic.

### 💱 Exchange rates {: #exchange-rates }

`fx_rates.rate` keeps 15 significant digits and 14 digits before the point. `storable_fx_rate()` gives a rate as the
column keeps it (`truncate_fx_rate()`: 15 significant digits, rounded down, every decimal place within them), or
`None` when it:

- is not finite, or has more than 14 digits before the point;
- is 0, or closer to zero than `1E-100`: a rate is never 0, since its inverse and the conversions divide by it;
- reaches `1E+14` as a double once truncated: `99999999999999.995` has 14 digits before the point, but SQLite would
  store it as `1E+14`, which the reads skip.

It counts digits as `decimal_limit_issue()` does, so `1E+1000000` and `1E-2000000` are refused, never an overflow or a
zero. Neither decimals nor significant digits are refused: a rate is truncated.

| Source | When the rate does not fit |
|--------|----------------------------|
| A manual rate (`POST /api/v1/fx/currencies/rate`) | Checked as it will be stored (pair in alphabetical order, rate inverted when needed), refused naming its pair, date and the limits |
| A provider | Skipped, with one warning per pair |

The conversions read only the rates from `1E-100` up to below `1E+14` (`usable_fx_rate_bounds()`): an infinite, 0 or
20-digit rate an older release stored is a missing rate. See
[FX Configuration & Routing](../../backend/fx/configuration/auto-sync.md#chain-dates-writes-and-counters) and
[FX Architecture](../../backend/fx/architecture/rate-reads.md#convert-bulk-window).

## 🕒 Timestamps {: #timestamps }

Every timestamp column (`created_at`, `updated_at`, `fetched_at`, `expires_at`, `email_verified_at`,
`last_fetch_at`…) holds **UTC without an offset**: SQLite has no timezone type, and the text on disk reads
`2026-10-22 10:00:00.123456`.

`price_history.fetched_at` is the time of the row's last change, not of its last read: a live quote equal to today's
row stamps nothing
([Current Quotes and Today's OHLC](../../backend/assets/architecture/current-quotes.md#current-quotes-and-todays-ohlc)).

- **Column type.** Every `datetime` field of a model declares `sa_type=UtcDateTime`
  (`backend/app/db/utc_datetime.py`): a column over `DateTime` that keeps the text above on disk and speaks aware UTC
  in Python. A test fails for any field left on the plain `DateTime`. A new timestamp field follows the pattern:

    ```python
    created_at: datetime = Field(default_factory=utcnow, sa_type=UtcDateTime)
    ```

- **Write.** The application writes `utcnow()` (`backend/app/utils/datetime_utils.py`), an aware UTC datetime. An
  aware datetime in another zone is converted to UTC by the column.
- **A naive datetime is refused** with `ValueError`: its zone is unknown, so the writer says what it means
  (`utcnow()`, or `.replace(tzinfo=UTC)` when it is known to be UTC).
- **Read.** A value read back is an aware UTC datetime. It compares with `utcnow()` as it is, and `isoformat()` ends
  in `+00:00`; the API schemas' `UTCDateTime` type serializes it with `Z`.
- **`ensure_utc()`** is for values from outside the database (an ISO string, a naive value of a file); on a column
  value it is redundant.
- **No migration.** The type changes what Python sees, not what the file holds: every database, backup and restore
  reads as it is. SQL written by hand (`post_migration`, the restore) writes the text itself and does not pass through
  the type.

## 📏 `asset_type` and `transactions.type` lengths {: #enum-column-length }

`assets.asset_type` and `transactions.type` are plain `VARCHAR` columns with no `CHECK` constraint. The allowed values
live in the Python enums (`AssetType` and `TransactionType` in `backend/app/db/models/enums.py`), so adding a value is a code
change, not a migration.

`001_initial` declares both columns `VARCHAR(32)`. A schema built from the migrations on an engine that enforces
lengths gets that.

??? info "Data from an earlier version"

    A database created by an earlier `001_initial` declares both columns `VARCHAR(14)`, shorter than
    `ETF_REAL_ESTATE` (15 characters). No migration rebuilds `assets` and `transactions` for it, on purpose: SQLite
    does not enforce a declared length, so both declarations accept the same values.
