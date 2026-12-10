# 🔒 Balance Validation

Transaction batches perform a final **end-of-day balance replay** before the response is finalized. The stage wrapper
is `transaction_batch_stages.validate_balances()`; the broker replay itself is
`TransactionService._validate_broker_balances()`, from `TransactionBalancesMixin` in `balances.py`.

This is validation inside the caller's current database transaction. It is not a commit and it does not own rollback.

---

## 🧭 Pipeline Boundary

Balance replay is the last stage of `execute_batch()`. It runs after delete, split, update, updated-pair validation,
create, promote, create-link resolution, charge links (`link_charges`), inline WAC/FX handling and required-cost-basis
validation.

`TransactionBatchContext.earliest_date_by_broker` is updated by successful mutation stages. For each broker, the
context keeps the minimum date reported by those operations; a moved update uses the earlier of its old and new
dates. Immediately before replay, `validate_balances()`:

1. calls `session.flush()` so queries see the staged mutations;
2. maps successful result IDs back to their operation and batch index, for issue attribution;
3. calls `_validate_broker_balances(broker_id, from_date, batch_tx_ids=...)` for each affected broker.

---

## ⚖️ What Is Validated

Two independent dimensions are tracked per broker:

| Dimension | Unit | Violation |
|-----------|------|-----------|
| **Cash** | Amount per currency code | End-of-day cash balance below zero |
| **Asset holdings** | Quantity per asset ID | End-of-day asset quantity below zero |

Broker settings control each check:

| Broker flag | Effect when `True` |
|-------------|-------------------|
| `allow_cash_overdraft` | Negative cash is permitted |
| `allow_asset_shorting` | Negative asset quantity is permitted |

When both flags are true, `_validate_broker_balances()` returns without querying or replaying transactions.

---

## 📅 End-of-day Replay

For an incremental replay beginning at `from_date`, the service first obtains cash and asset balances from all rows
with `date < from_date` (`_get_balances_before_date()`, summed in Python, never in SQL: see
[Balance Queries](service/balances.md#balance-queries)). It then queries the broker's rows from `from_date` onward.

The two dimensions are checked by separate walks, each applying every row of a date before looking at its balances:

```text
balances = SUM(all rows before from_date)

cash_hit  = first_negative_cash(movements, opening=cash, check_days=(from_date,))
            # skipped when allow_cash_overdraft; native_cash.py
asset_hit = _first_negative_asset(rows, asset_balances, from_date)
            # skipped when allow_asset_shorting or there are no rows

raise the error of the lowest day; on a tie, cash wins (cash_hit.day <= asset_hit day)
```

- Cash is read by `financial_math.native_cash.first_negative_cash`. The opening cash is checked on `from_date` even
  when no transaction follows it.
- Quantities are checked by `_first_negative_asset`, which visits `from_date` and every later transaction day.
- Only one error is raised per broker.

**End-of-day, not intraday.** Opposing movements on the same date are netted before validation. A later date cannot
repair an earlier negative close, because each visited date is checked before replay advances.

!!! example "Same day, later day"

    A broker that does not allow overdraft has 0 EUR. On 3 March you buy for 100 EUR and deposit 100 EUR: the day closes at 0, valid. If the
    deposit is dated 4 March instead, 3 March closes at −100 EUR and the batch is refused with
    `balanceCashNegative`, although 4 March closes at 0.

### 🗓️ Which days are visited {: #visited-days }

The replay visits only the days that hold a transaction, plus `from_date`, because the balances carried into it may
already be negative. No balance changes on a day without transactions, so the first negative close always falls on
one of them: the result is the one a walk over every calendar day gives.

Without a `from_date`, the visited dates are the transaction days alone, from the broker's first row. That is the full
replay `BrokerService` runs when an update turns `allow_cash_overdraft` or `allow_asset_shorting` off.

The cost grows with the number of days that hold a transaction, not with the calendar span between them. Dates outside
the allowed range cannot be written (see [Transaction dates](service/input_limits.md#transaction-dates)).

Starting at the earliest affected date keeps backdated creates, deletes, splits, promotions and updates correct
without replaying the broker's complete history on every batch.

---

## 🚨 Issue Shape and Stop Condition

`BalanceValidationError` is defined in `backend/app/services/transactions/transaction_batch_context.py` and carries:

```python
broker_id: int
date: date
currency_or_asset: str
balance: Decimal
code: str
params: dict
batch_index: int
batch_operation: str
```

The two stable validation codes are:

| Code | Condition |
|------|-----------|
| `balanceCashNegative` | A currency closes a day below zero |
| `balanceAssetNegative` | An asset quantity closes a day below zero |

### 🧱 Unreadable rows stop the replay {: #unreadable-rows }

Before either check, the replay counts the broker's transactions whose quantity or amount cannot be read, every date
included, with `count_unreadable_rows()` (`unreadable_rows.py`). A stored value that is no number reads `None`.
Replayed anyway, such a row would be skipped by the starting balances (a wrong balance, the batch checked against it)
and break the walk (a codeless error).

Any such row stops the replay with a third code, at index −1, since it is the broker's and not a row's:

| Code | Condition |
|------|-----------|
| `ledgerUnreadable` | `params {brokerId, count}`: that many transactions of the broker hold a value that is not a number, so its balances cannot be checked |

The broker's list cannot show such rows either; the way out is a data repair. A broker that allows both overdraft and
shorting is not replayed, so it is not refused either.

### 🖥️ What the user sees {: #balance-issue-messages }

The frontend turns each code into `transactions.errors.<code>` (`resolveIssueMessage()` in
`frontend/src/lib/features/transactions/resolveValidationMessage.ts`): *Saving would cause … to go negative … on
{date} at {brokerName}*. The bulk workspace groups these issues under *This configuration causes data
inconsistencies* (`transactions.validate.balanceIssuesHeader`), each with the workspace rows that contribute to it.

### 🎯 Attribution and stop {: #attribution-and-stop }

When possible, the replay attributes the issue to the last staged batch transaction that reduced that currency or
asset on the failing date. Otherwise it uses operation `create` and index `-1` as a broker-level fallback.

`validate_balances()` wraps the broker loop in one `try` block. It catches the first `BalanceValidationError`, appends
one `TXValidationIssue` and exits the stage: it does not collect later balance exceptions from other currencies, dates
or brokers. An unexpected replay exception likewise becomes one broker-level balance-validation issue.

---

## 🔁 Transaction Ownership

The replay only flushes the session. Neither the stage nor `execute_batch()` calls `commit()` or `rollback()`:

- `/transactions/validate` always rolls back after receiving the response;
- `/transactions/commit` commits only when `response.committed` is true;
- any balance issue makes `committed` false, so the commit route rolls back all staged mutations.

This caller-owned boundary makes a multi-broker batch atomic, while the same service pipeline powers a dry run.

---

## ❓ Why End-of-day Instead of a DB Constraint?

Running balances depend on the aggregate of all prior rows and cannot be expressed as a simple row constraint.
Checking once after all rows of a date avoids rejecting a valid same-day set merely because of insertion order, while
still rejecting a negative close before a later day's deposit or acquisition can mask it.

---

## 🔗 Related

- 🏗️ **[Transaction Service](service/index.md)** — Ordered stages and response semantics
- ✂️ **[Split & Promote](split_promote.md)** — Mutations that feed the replay boundary
- 📖 **[Access Control (RBAC)](../../architecture/access_control/broker_roles.md)** — Broker ownership model
