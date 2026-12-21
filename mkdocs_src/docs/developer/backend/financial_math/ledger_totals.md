# 🧾 Cash and Ledger Checks

Two calculations read the ledger rows with no price or rate: the first negative cash day, and the control totals of
a backup.

---

## 🔻 The First Negative Cash Day {: #first-negative-cash }

`native_cash.first_negative_cash(movements, *, opening=None, check_days=())` answers one question for one broker: on
which day, first, does its balance in a currency **end** below zero?

It returns a frozen `NegativeCash`, or None when no balance goes below zero:

- `day`, `currency`, and `balance`: the currency's balance at the end of that day;
- `reducers`: that day's movements of that currency that lowered it, in input order, so the caller picks the one to
  blame.

It is the cash half of the balance validator: `_validate_broker_balances()` in `transactions/balances.py` calls it
([Balance Validation](../transactions/balance_validation.md)).

| Input | Meaning |
|-------|---------|
| `movements` | `CashMovement`s of **one** broker, in any order; movements of more than one broker raise `ValueError`. The balance is the counted amount, `CashMovement.native` |
| `opening` | The balance of each currency before the first movement: `native_balances()` of the earlier rows, the validator's `_get_balances_before_date()` |
| `check_days` | Days to check even without a movement, such as the validator's first day |

- **End of day.** Each day's movements are applied in their order, then every balance is checked, so a deposit and a
  payment on the same day never read as red in between.
- **Only the days that matter.** The walk visits the days with a movement and the `check_days`, never the days in
  between: a movement dated 9999-12-31 costs one step.
- **Which currency.** On a day with several currencies below zero, the first one met wins: `opening`'s order, then the
  order the walk first met each currency.
- **Only cash.** Quantities are the caller's.

Tests: `test_first_negative_cash.py` (`test_services/test_financial_math/`), run by `./dev.py test services financial-math`.

---

## 🧾 Ledger Control Totals {: #ledger-totals }

`ledger_totals.py` reduces the transaction ledger to its control totals — the cash of every broker in each currency
and the quantity of every position — read from the rows alone, with no price, rate, cost, setting or clock.

1. The instance backup writes them into a backup's manifest.
2. The check of a restore recomputes them on the archive's copy, once upgraded to the app's schema, and compares them
   before the restore is confirmed.
3. A difference is a warning in the check's report, never a refusal: a migration may correct data.

### 📜 The Contract {: #ledger-totals-contract }

| Name | Contract |
|------|----------|
| `CONTROL_TOTALS_VERSION` | `1`. It names the method — what is summed and how it is written — so a change to either bumps it: totals of another version are not comparable |
| `ControlTotals(version, cash, quantities)` | Frozen dataclass with slots, compared by value. `cash` holds `(broker_id, currency, balance)` lines and `quantities` `(broker_id, asset_id, quantity)` lines, each sorted by its key, with no zero line: an absent line is zero |
| `position_quantities(transactions, as_of=None)` | Pure. `{broker_id: {asset_id: quantity}}` over the rows dated on or before `as_of` (every row when `None`), by the portfolio engine's rule: every row with an asset and a non-zero quantity, whatever its type. Like `native_balances()`, it keeps a line whose rows cancel out, at zero |
| `control_totals(transactions)` | Pure. The cash is `native_balances()` over `cash_movement_from_transaction()` of every row (a row without a currency moves no cash), the quantities are `position_quantities()`. The sums are exact: they run in a local decimal context that raises `decimal.Inexact` instead of rounding, and leave the caller's context as it was |
| `compute_control_totals(session)` | Async. The totals of the whole ledger `session` reads: a named read point of the layer ([rule 1](layer_rules.md#layer-rules)) |

**What `compute_control_totals()` reads.** Only the session it is given, and only the columns the totals need (`id`,
`type`, `date`, `broker_id`, `asset_id`, `currency`, `amount`, `quantity`), in keyset blocks of `_BLOCK_SIZE` (5,000)
rows by primary key.

- It sums in Python, never with an SQL `SUM`: on SQLite a `Numeric` column goes through a float.
- It reads no price, rate or setting, makes no network call, never asks for today's date and keeps no module cache,
  so it can run on a backup's copy of the database in the same process as the live one.

### 🔤 The JSON Form {: #ledger-totals-json }

`to_json()` writes the version, then the lines in order, with the keys below; for the reference ledger of the tests:

```json
{
  "version": 1,
  "cash": [
    {"broker_id": 1, "currency": "EUR", "balance": "278.5"},
    {"broker_id": 1, "currency": "USD", "balance": "545.5"},
    {"broker_id": 2, "currency": "EUR", "balance": "107"},
    {"broker_id": 2, "currency": "USD", "balance": "510"}
  ],
  "quantities": [
    {"broker_id": 1, "asset_id": 10, "quantity": "1"},
    {"broker_id": 2, "asset_id": 10, "quantity": "4"},
    {"broker_id": 2, "asset_id": 11, "quantity": "0.000001"}
  ]
}
```

Every amount is canonical decimal text — plain notation without trailing zeros (`"510"`, not `"510.000000"`; `"100"`,
not `"1E+2"`), `"0"` for zero, never `"-0"` — so one ledger has one text.

`ControlTotals.from_json(data)` is the inverse of `to_json()` and raises `ValueError` for another version or a
malformed document. Read `version` before calling it: totals of another version are not comparable, which is not the
same as a difference.

`from_json()` reads an amount only as `to_json()` writes it.

- **Accepted:** an optional `-`, then at most 700 ASCII digits before the point and 700 after it, the precision of
  the exact context.
- **Refused with `ValueError`:** everything else that `Decimal` would also take — an exponent (`"1E+9"`), a `+`,
  spaces, `_`, other scripts' digits.
- **Why:** a manifest written by hand, or damaged, could otherwise make `_canonical()` write an exponent out in full;
  `"1E+50000000"` alone costs about 121 MB.
- **Round trip:** it holds for every total within that bound, and every ledger the database can hold stays within it:
  an amount or a quantity is a double read back at 15 significant digits, so its digits lie between `1E+309` and
  `1E-324`, and a sum of any number of them spans fewer than 700.

### 🤝 What the Totals Promise {: #ledger-totals-promises }

- **The whole instance.** Every broker at 100% and every row, whatever its date: no user, share or scope.
- **Blind to the row type.** A migration that reclassifies the halves of a `TRANSFER` as `ADJUSTMENT`s, or those of a
  `CASH_TRANSFER` as a `WITHDRAWAL` and a `DEPOSIT`, changes nothing; nor do a row's date, its transaction id or the
  order the rows are read in.
- **A difference means a row lost, added or altered** in broker, asset, currency, amount or quantity.
- **Dust is kept.** A quantity at or below `QUANTITY_DUST_THRESHOLD` (`services/platform/data_quality_thresholds.py`),
  which the Dashboard does not list as a holding, keeps its line: a control total sees every unit.
- **No cost basis.** `cost_basis_override` is never read: a cost basis depends on rates and on the WAC and FIFO rules,
  and carrying it would bump the version at every change of those rules.
- **Ids local to the instance.** Lines are keyed by `broker_id` and `asset_id`, which mean something only inside one
  instance: the totals compare a restore of the whole instance with its own backup.

`test_ledger_totals.py`, in `test_services/test_financial_math/` (`services financial-math`), pins this contract on a
reference ledger — each promise above, the canonical text, the exact sums, the parity with the average-cost fold and
`native_balances()` — and runs `compute_control_totals()` on private SQLite files under `tmp_path`, several in one
process, as a restore check reads them. Its static guard parses the module's source: no SQL `SUM`, no settings, module
cache, FX service, price, rate or clock.
