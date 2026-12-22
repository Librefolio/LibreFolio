# 🚪 Entry Point — `execute_batch()`

The `/transactions/validate` and `/transactions/commit` routes call the same method:

```python
async def execute_batch(
    self,
    creates_raw: List[dict],
    updates_raw: List[dict],
    deletes: List[int],
    splits_raw: List[dict] | None = None,
    promotes_raw: List[dict] | None = None,
    user_id: Optional[int] = None,
    commit: bool = False,
) -> TXBatchResponse:
```

Its order is contractual:

```mermaid
flowchart LR
    Parse["parse +<br/>input checks"] --> Acc["preload and<br/>authorize"]
    Acc -->|"denied, integer digits<br/>or date refused"| Early["early response"]
    Acc --> Mut["delete · split · update<br/>create · promote · links"]
    Mut --> Cost["WAC · cost basis"] --> Bal["balance replay"] --> Resp["response"]
```

| # | Stage call | Purpose |
|---|------------|---------|
| 1 | `parse_inputs()`, `check_decimal_limits()`, `check_dates()`, `check_cost_basis_sign()` | Parse create, update, split, and promote rows independently; then check every value against its column's limits, every date against tomorrow, and every manual cost basis against 0 (see [Limits, Signs and Dates](input_limits.md)) |
| 2 | `preload_and_authorize()` | Load referenced rows, collect touched brokers, and require `EDITOR` access |
| 3 | `apply_deletes()` | Stage valid deletions |
| 4 | `apply_splits()` | Split linked pairs before any dependent update |
| 5 | `apply_updates()` | Apply and validate merged update state. A field left out keeps the stored value; `description` or `tags` sent empty (`null`, `[]`, spaces only) clears it. For an explicit `cost_basis_override: null` see [Persisted Cost Basis](../wac/persisted_cost_basis.md#an-explicit-null-in-an-update) |
| 6 | `validate_updated_pairs()` | Re-check shared description and tags on updated linked pairs: emptying them on one row alone is refused |
| 6b | `warn_inverted_updated_pairs()` | Warn when an update leaves a pair's arrival before its departure (see [Linked Pairs](pairs.md#linked-pairs)) |
| 7 | `apply_creates()` | Add and flush valid creates so generated IDs are available |
| 8 | `apply_promotes()` | Resolve saved or same-batch rows and promote them in place |
| 9 | `resolve_create_links()` | Resolve unconsumed create correlation groups into reciprocal database links |
| 9b | `link_charges()` | On the batch's final state, resolve the parent each charge names and write, change or remove its link (see [Linked Charges](charges.md#linked-charges)) |
| 10 | `compute_wac_and_fx_issues()` | Run create/update auto-WAC, turn missing FX data into issues, and refuse an Auto row with nothing to average (see [Inline Batch Auto Modes](../wac/auto_modes.md#inline-batch-auto-modes)) |
| 11 | `validate_cost_basis()` | Flush and enforce the required cost basis after WAC and promote handling |
| 12 | `validate_balances()` | Flush and replay end-of-day balances from each broker's earliest affected date |
| 13 | `finalize_response()` | Derive `committed`, result statuses, counts, and WAC output |

---

## 🧳 Shared batch context

`TransactionBatchContext.from_inputs()` normalizes the optional split and promote lists and stores all state that
must survive across stages:

- parsed rows with their original per-operation indices;
- `issues` (blocking), `warnings` (non-blocking) and per-operation `results`;
- preloaded transactions and the touched-broker set;
- the earliest affected date per broker;
- every row `apply_creates()` flushed, by its create index (`created_by_index`): the row a create's Auto cost is
  written on;
- transient create-correlation groups and the groups consumed by promote;
- optional inline `wac_results`;
- `commit_requested`, which affects only the final response.

Keeping this state explicit lets each stage stay independently readable inside one session.

---

## 🧯 Error collection boundaries

Raw create, update, split, and promote rows are parsed leniently, and the mutation loops append row-level failures
while continuing with other rows. This is not a promise that every possible error is collected:

- **An early response.** `execute_batch()` answers right after `preload_and_authorize()`, before the mutation stages
  run, on any of: an `accessDenied` issue, a checked value past its column's digits before the decimal point (see
  [Decimal limits](input_limits.md#decimal-limits)), or a date out of range (see
  [Transaction dates](input_limits.md#transaction-dates)). The response has `committed=False`, the issues collected
  so far, and empty results.
- **Inline WAC** is skipped when a non-balance issue already exists.
- **The balance replay** catches the first balance exception and does not continue through the remaining broker and
  date replays.

---

## 🔁 Session and Response Semantics

`execute_batch()` mutates and flushes the `AsyncSession` supplied to `TransactionService`. It never calls `commit()`,
`rollback()` or `begin()`, never creates a savepoint, and never opens a replacement session. The `commit` argument
only selects the response that `finalize_response()` builds.

| Caller | Service response | Caller action |
|--------|------------------|---------------|
| `/transactions/validate` (`commit=False`) | `committed=False`, whether clean or not | Always `session.rollback()` |
| `/transactions/commit` (`commit=True`), no issues | `committed=True` | `session.commit()` |
| `/transactions/commit` (`commit=True`), any issue | `committed=False`; successfully staged results become `simulated` | `session.rollback()` |

`TXBatchResponse` has no `rolled_back` field. Its transaction-specific contract is:

| Field | Meaning |
|-------|---------|
| `committed` | Whether the commit route is allowed to commit this batch |
| `issues` | Structured `TXValidationIssue` entries: each one blocks the commit |
| `warnings` | Structured `TXValidationIssue` entries that never block a commit and correct nothing; `[]` when nothing warns. Present in every response, committed or not |
| `results` | Per-operation `operation`, original `index`, affected `ids`, optional create `link_uuid`, and `status` |
| `success_count` | Number of operations staged successfully; this is not proof that their rows persisted |
| `wac_results` | Optional WAC output for create/update rows using `auto` or `auto-detail` |

The response also inherits `errors` from `BaseBulkResponse`; transaction validation failures are reported through
`issues`. On a dry run, a successfully staged result keeps status `success` even though the route rolls back. On a
failed commit request, those same staged results are marked `simulated`.

**Multi-broker atomicity at the route boundary**: a batch may span brokers, but the commit route persists none of it
when `committed=False`.

---

## 🔐 Access Control

`preload_and_authorize()` derives the access scope from parsed creates and from the database rows referenced by
updates, deletes, splits, and saved promote references.

1. `_denied_brokers()` calls `_check_broker_access(..., min_role=UserRole.EDITOR)` once per distinct touched broker.
2. `_append_access_issues()` refuses each row that touches a denied broker, on that row's own coordinates: one
   `accessDenied` issue, with params `{"brokerId": id}`, per row and denied broker.

| Row | Issue `operation`, `index` | `ref_id` |
|-----|----------------------------|----------|
| Create on a denied broker | `create`, the row's index | `None` |
| Update or delete | `update` / `delete`, the row's index | The saved transaction it names |
| Split or promote | `split` / `promote`, the row's index | The saved leg on the denied broker: two issues when the two legs sit on two denied brokers |
| Promote leg named by `link_uuid` | — | None added: the create it names already carries the refusal |
| No row (fallback) | `create`, `-1` | `None` |

- A row that touches the same denied broker twice, such as a split of an intra-broker `FX_CONVERSION`, gets one
  issue.
- The fallback covers a denied broker that no row explains, so a denial is never silent.
- The bulk editor maps `operation:index` back to its rows, so the refusal lands on the row that caused it: for
  example the receiving leg (`1b`) of a new `TRANSFER` whose destination is a broker the user can only view. It labels
  an issue with a negative index by the broker in `params.brokerId`.

When a broker is denied, `preload_and_authorize()` returns `True` and `execute_batch()` responds before any delete,
split, update, create, or promote is applied.

Role hierarchy is `OWNER > EDITOR > VIEWER`; mutation requires at least `EDITOR`.
