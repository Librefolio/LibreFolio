# 🧾 Transaction Service Architecture

`TransactionService` holds the transaction batch, `execute_batch()`, behind `/transactions/validate` and
`/transactions/commit`, plus the deletion of a broker's transactions and the balance queries. Batch execution is split
across these source modules, in `backend/app/services/transactions/`:

| File | Responsibility |
|------|----------------|
| `transaction_service.py` | `TransactionService`: the `execute_batch()` orchestrator and `delete_by_broker()`, composed of the mixins below |
| `access.py` | `TransactionAccessMixin`: broker access checks, once per broker a batch touches |
| `validation.py` | `TransactionValidationMixin`: asset event links, the rows that require a cost basis, linked-pair rules |
| `queries.py` | `TransactionQueryMixin`: the transaction query, partner brokers, rows by id |
| `balances.py` | `TransactionBalancesMixin`: the balance replay and the balances at a date |
| `event_suggestions.py` | `TransactionEventSuggestionsMixin`: asset events a transaction can link to (`suggest_events_bulk()`) and the list of transactions that have none (`event_reconciliation()`) |
| `promotion.py` | `TransactionPromotionMixin`: transfer promotion, the split and promote type maps, promote suggestions |
| `auto_cost.py` | `TransactionAutoCostMixin`: WAC dispatch for the Auto cost basis |
| `unreadable_rows.py` | `count_unreadable_rows()` and `UnreadableLedgerError`: the transactions whose stored value cannot be read, counted before the Auto cost's pool and a broker's balances |
| `transaction_batch_context.py` | `TransactionBatchContext` and the balance-replay exception shared across stages |
| `transaction_batch_stages.py` | The stages that open and close a batch: parse, the decimal-limit, date and cost-basis-sign checks, preload and access, balance replay, response |
| `batch_edits.py` | Deletes, splits, updates, and the check of updated linked pairs |
| `batch_creates.py` | Creates, promotes, and the links between the legs of new pairs |
| `batch_costs.py` | WAC and FX issues, and the required cost basis |
| `charges.py` | Linked charges: the one module that reads and writes `parent_transaction_id`. The rules of a link, the batch stage `link_charges()`, the charges of some parents, the list filters `parent_ids` and `without_parent` |

The public orchestrator is a short method that makes the execution order explicit; each stage lives in its own
module.

---

## 🧰 Responsibilities

| Area | Owner |
|------|-------|
| **CRUD and pair helpers** | `TransactionService` |
| **Batch inputs and cross-stage state** | `TransactionBatchContext` |
| **Access scope and ordered mutations** | `transaction_batch_stages.py` (access), `batch_edits.py` and `batch_creates.py` (mutations) |
| **Linked-pair persistence** | Stage code writes reciprocal `related_transaction_id` values |
| **WAC** | `_compute_wac_for_auto_items()` delegates to `compute_wac_iterative()` |
| **Balance validation** | The final mutation stage flushes, then replays each affected broker from its earliest affected date (see below) |
| **Transaction completion** | The API caller commits or rolls back; the service does neither |

The balance replay reads the cash through `financial_math.native_cash.first_negative_cash`, never summed by hand.

- A broker without `allow_cash_overdraft` is refused on a negative cash, even when it is the opening one and no
  transaction follows the first affected date.
- The quantities walk the same days.
- The lowest day wins, the cash on a tie.

Details: [Balance Validation](../balance_validation.md).

---

## 🗺️ The Pages of This Section

| Page | What it covers |
|------|----------------|
| 🚪 **[The Batch Pipeline](batch.md)** | `execute_batch()`: its stages in order, the shared context, the response, and access control |
| 📏 **[Per-type Rules](type_rules.md)** | The business rules each created, updated and promoted row meets, read from `TX_TYPE_METADATA`, and how their errors reach the client |
| 🔢 **[Limits, Signs and Dates](input_limits.md)** | The checks that run before the mutations: decimal limits, cost basis sign, transaction dates |
| 🔗 **[Linked Pairs](pairs.md)** | The three paired types, their rules, and the split type map |
| 💸 **[Linked Charges](charges.md)** | A FEE or TAX pointing at its parent transaction |
| 🔁 **[Event Reconciliation](event_reconciliation.md)** | The transactions that could link an asset event and have none |
| 🗑️ **[Broker Deletion](broker_deletion.md)** | `delete_by_broker()`: what happens to the other half of a cross-broker pair |
| ⚖️ **[Balance Queries](balances.md)** | `get_balances_at_end_of()`, and where valuation starts |

---

## 🔗 Related

- ⚖️ **[WAC & Cost Basis](../wac/index.md)** — Cost basis computation engine
- ✂️ **[Split & Promote](../split_promote.md)** — Composite transaction operations
- 🔒 **[Balance Validation](../balance_validation.md)** — Cash/asset balance enforcement
- 📖 **[Access Control (RBAC)](../../../architecture/access_control/broker_roles.md)** — Role model
