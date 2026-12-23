# 🔢 Limits, Signs and Dates

Three checks run in `transaction_batch_stages.py` right after the parse, before access is checked and before any
mutation: `check_decimal_limits()`, `check_dates()` and `check_cost_basis_sign()`, in that order.

| Check | Code | Stops the batch early |
|-------|------|-----------------------|
| [Decimal limits](#decimal-limits) | `significantDigitsExceeded`, `integerDigitsExceeded` | Only for digits before the decimal point, or a value that is not finite |
| [Transaction dates](#transaction-dates) | `dateOutOfRange` | Yes |
| [Cost basis sign](#cost-basis-sign) | `costBasisNegative` | No |

All four codes are in `TXValidationCode`, listed by `GET /transactions/types` → `validation_codes`. Every issue keeps
the batch from being committed (`finalize_response()`: any issue means `committed=False`).

A broker import (BRIM) confirms through this batch, so its rows meet all three checks when the bulk workspace
validates or saves them, never when the import builds them. Its figures arrive within the 15 significant digits: the
parse rounds a longer one and says so with `values_rounded`
([Digits of a figure](../../../architecture/patterns/brim_plugin_guide/import_rules.md#decimal-places)). The workspace then shows the refusal with the batch's
other issues.

---

## 🔢 Decimal limits {: #decimal-limits }

`check_decimal_limits()` reads every parsed create and update, and the cost basis each promote resolves
(`resolved_fields.cost_basis_override`, a merged value only an API client sends: see
[Request shape](../split_promote.md#promote-request-shape)) on the same `cost_basis_override` column.

| Value | Digits before the decimal point |
|-------|---------------------------------|
| `quantity` | 15 |
| `cash.amount` | 15 |
| manual `cost_basis_override`, a per-unit price | 12 |

Any of them has at most 15 significant digits, and as many decimal places as it has within them.
`decimal_limit_issue()` (`backend/app/db/precision.py`) takes the digits before the point (`max_integer_digits()`)
from the model, and does not count trailing zeros.

!!! example "Decimals pass, digits do not"

    A quantity of `0.00000000012345` (14 decimal places, 5 significant digits) is accepted. A cash amount of
    `1234.56789012345678` (18 significant digits) gets `significantDigitsExceeded`, max 15.

An Auto cost basis (`cost_basis_mode` `auto` or `auto-detail`) is not checked: the batch recomputes its amount and
reads only its currency (`auto_cost.py`). The preview's average the form sends back, 100 / 3 in full, is no value of
the user's.

### 🧾 The decimal-limit issue

A value over a limit is refused, never rounded:

- one issue per field, with code `significantDigitsExceeded` or `integerDigitsExceeded`;
- the first in that order when a value is over both, and `integerDigitsExceeded` also for a value that is not finite
  or closer to zero than `1E-100`;
- params `{"max": N}`, and `field` `quantity`, `cash.amount` or `cost_basis_override`;
- a promote's issue has `operation` `promote` and the promote's index.

The English `error` names the field and the limit, such as *Quantity: at most 15 digits before the decimal point*. The
frontend puts the field label in front of the two codes, listed with `dateOutOfRange` in `FIELD_PREFIXED_CODES`
(`resolveValidationMessage.ts`): *Quantity: At most 15 significant digits*
(`transactions.errors.significantDigitsExceeded`). The other reads `transactions.errors.integerDigitsExceeded`,
*At most {max} digits before the decimal point*.

### ⏹️ When the batch stops

The issue keeps the batch from being committed, but the row stays in it. The later stages still apply it, so a linked
pair is not broken by it, and the batch's other issues are reported with it. The inline WAC is skipped, as for any
non-balance issue.

The batch stops early when a checked value has more digits before the decimal point than its column takes, or is not
finite, whatever code its issue got: a quantity of 400 digits keeps `significantDigitsExceeded`, the first in order.
`check_decimal_limits()` then returns `True`, and `execute_batch()` answers right after `preload_and_authorize()` with
the early response of a denied access: `committed=False`, the issues collected so far, no results. A value below
`1E-100` gets `integerDigitsExceeded` without stopping the batch.

The stages after it compute with the values (products, averages, the double a REAL stores), and a value that large
would break them with a 500 where the user is owed the issue.

### 🔌 Figures a plugin computes

A figure a plugin computes instead of reading it, such as a per-unit cost from a total, is rounded by the plugin (see
[Digits of a figure](../../../architecture/patterns/brim_plugin_guide/import_rules.md#decimal-places)). On a `RealDecimal`
column (a quantity, a cash amount or a per-unit cost) it then meets no `significantDigitsExceeded`. No rounding
takes away digits before the decimal point, which are checked as for any other value. The column types are in
[Decimal Columns](../../../architecture/database/column_types.md#decimal-columns).

### 📐 The exponent bound

Above these limits sits the exponent bound of the currency schema (see
[Decimal Columns](../../../architecture/database/column_types.md#decimal-columns)). A `Currency` amount whose exponent
(`Decimal.adjusted()`) is outside ±100, `0E-999999999` included, never reaches `check_decimal_limits()`:

- a cash amount, a cost basis, or the cost basis a promote resolves;
- the lenient parse refuses its row, or its promote: a `value_error` issue on the field (`cash.amount`,
  `cost_basis_override.amount`), no `params`;
- as with any parse refusal, the batch's other operations are still checked, and nothing is committed.

A quantity is no `Currency`: `1E+1000000` units still get `integerDigitsExceeded`.

---

## 📅 Transaction dates {: #transaction-dates }

`check_dates()` runs right after `check_decimal_limits()`. A transaction's date may be no later than tomorrow by the
server's calendar: `latest_range_end()` (`utils/datetime_utils.py`) is `server_today()`, the server's local date, plus
one day, and `latest_transaction_date()` returns it.

There is **no first date**: a transaction of 1850, or of the year 1, is written like any other, and the engine and the
lots replay it from its own day. The protection against a typo in the year is in the interface (`preFloorDate.ts`): the
form and the import review flag a date earlier than 1900, and the bulk editor asks for one confirmation, for all its
rows, at **Save All**.

The last day is also the last one a price or a rate written by hand may carry. The stage reads:

- the `date` of every parsed create;
- the `date` of an update that sets one: an update that leaves an older row's date alone is not refused for it;
- the date a promote resolves (`resolved_fields.date`): it is typed, so one that is no date, or an explicit `null`, is
  already refused at the parse (see [Request shape](../split_promote.md#promote-request-shape)).

### 🧾 The date issue

Past the ceiling, the row gets one issue: code `dateOutOfRange` (`TXValidationCode.DATE_OUT_OF_RANGE`), `field`
`date`, `params` `{"max"}` as an ISO date. A promote's issue has `operation` `promote` and the promote's index; an
update's has the row's id as `ref_id`.

The frontend reads the code as `transactions.errors.dateOutOfRange`, *Not after {max}*, behind the field label
(`FIELD_PREFIXED_CODES`).

!!! example "A date two days ahead"

    On a server whose today is 19 October 2026, a create dated 21 October gets the English `error`
    *Date: not after 2026-10-20*; the app shows *Date: Not after 2026-10-20*.

`check_dates()` then returns `True`, and `execute_batch()` stops right after `preload_and_authorize()`, as for the
integer digits: the batch's usual 200, with `committed=False`, the issues collected so far and no results. It stops
because the stages after it replay a broker's days and look rates up at a row's date.

### ⏭️ Why tomorrow

The bound is tomorrow, not today, as slack for a user east of the server, whose today can already be the server's
tomorrow. No legitimate date goes further:

- the interface never offers a future date (`SingleDatePicker`, whose `allowFuture` is false by default);
- a broker import keeps only settled rows (the rule *The operation date, and only settled rows* of the
  [plugin guide](../../../architecture/patterns/brim_plugin_guide/import_rules.md#import-philosophy-currency-rules)): a
  plugin leaves a row whose settlement date the report puts ahead out until it has settled.

So a later date is a typing error.

---

## ➖ Cost basis sign {: #cost-basis-sign }

`check_cost_basis_sign()` runs after `check_decimal_limits()` and `check_dates()`, and refuses a manual cost basis
below 0. 0 stays allowed, `-0` included: a gift, the new shares of a split.

It reads the cost where `check_decimal_limits()` reads it (`_decimal_limit_values()`, `_promote_cost_amount()`):

- the manual `cost_basis_override` of a create, or of an update that sends one;
- the cost basis a promote resolves (`resolved_fields.cost_basis_override`).

An Auto cost basis (`cost_basis_mode` `auto` or `auto-detail`) is not checked: it is the batch's own average, not a
value of the user's.

### 🧾 The sign issue

Below 0, the row gets one issue:

- code `costBasisNegative` (`TXValidationCode.COST_BASIS_NEGATIVE`), `field` `cost_basis_override`;
- the row's `operation` and `index`, an update's id as `ref_id`, no `params`;
- the English `error` *Cost basis override: cannot be negative, 0 or more*.

The frontend reads the code as `transactions.errors.costBasisNegative`, *The cost basis can't be negative: enter 0 or
more.*, without the field label in front (it is not in `FIELD_PREFIXED_CODES`).

### ▶️ The batch goes on

Unlike the integer digits and the dates, the check does not stop the batch: a negative cost overflows nothing the
later stages compute. The row stays in the batch, so a linked pair is not broken by it, and the row's other refusals
come in the same answer: its digits, or a balance it takes below zero, which only the balance replay finds.
The inline WAC is skipped, as for any non-balance issue.

An update that does not send the cost is not checked: a row stored at a negative cost stays editable (notes, tags)
until its cost is touched. An update that sends that cost back, even unchanged, is refused; the app sends only the
fields that change (`buildUpdateDiff()`).

Run the tests from the repository root (`TestJ60*`):

```bash
./dev.py test services transaction-cost-basis-rule J60
```
