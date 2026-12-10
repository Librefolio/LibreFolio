# 📏 Per-type rules {: #per-type-rules }

`validate_transaction_business_rules()` (`backend/app/schemas/transactions/transactions.py`) checks the final state of
each created, updated and promoted row. Its callers:

- `TXCreateItem.validate_transaction_rules`, after the create-only rules 1–4;
- `_validate_updated_final_state()` (`batch_edits.py`);
- `_promoted_state_issues()` (`batch_creates.py`).

Rules 5–12c read the type's row of `TX_TYPE_METADATA` (`get_tx_type_metadata()`), the table `GET /transactions/types`
serves to the frontend, each time they run, so they follow any change to it.

| Rule | Reads | Refuses |
|------|-------|---------|
| 5 | `asset_mode`: `required` | A missing asset (`assetRequired`). `optional` (rule 6) checks nothing, and `forbidden` is left to a create's rules 3, 3b and 4 (an update or a promote cannot set an asset) |
| 7, 8 | `cash_mode`: `required`, `forbidden` | Missing cash (`cashRequired`); a cash movement (`cashForbidden`) |
| 9 | `event_compatible()` | An asset event link on another type (`eventTypeIncompatible`, its `allowed` param from `event_compatible_types()`) or without an asset (`eventRequiresAsset`) |
| 10, 11 | `quantity_sign`, `cash_sign` | A quantity, or a non-zero cash amount, of the wrong sign (`qtyPositive`, `qtyNegative`, `qtyZero`, `qtyNonzero`; `cashSignPositive`, `cashSignNegative`); a zero cash amount where `cash_sign` is `nonzero` (`cashNonzero`; see below for when) |
| 12 | `cost_basis_allowed()` | A `cost_basis_mode` where the type and side take no cost basis (`costBasisModeIncompatible`) |
| 12b | `cost_basis_allowed()`, `cost_basis_set` | A non-null `cost_basis_override` the request sets without a `cost_basis_mode` where the type and side take no cost basis, an `ADJUSTMENT` taking units out included (`costBasisNotAllowed`; see below) |
| 12c | `cost_basis_auto` | `cost_basis_mode` `auto` or `auto-detail` on a type whose cost basis is a stated value, today the `REWARD` (`costBasisAutoNotAllowed`, params `{type, mode}`) |

Which rows take a cost basis is explained in
[Persisted Cost Basis](../wac/persisted_cost_basis.md#which-rows-take-one).

---

## 🔄 Four rules that judge only a change

Four refusals, in an update, hold only when their field changes:

| Refusal | Type | Field that must change |
|---------|------|------------------------|
| `cashForbidden` | `TRANSFER` | cash |
| `qtyZero` (a non-zero quantity) | `FX_CONVERSION` | quantity |
| `qtyNonzero` (a zero quantity) | `TRANSFER` | quantity |
| `cashNonzero` (a zero cash) | `FX_CONVERSION`, `CASH_TRANSFER` | cash |

`changed_rule_fields()` compares the row by value with `stored_rule_values`, the row as stored before the batch. So a
row stored outside the table stays editable: its notes, tags or date, or the field re-sent as stored.

- A promote changes the type, which counts as a changed cash and quantity, so it checks all four.
- A create (`changed_fields=None`) keeps them in its own rules 2, 3 and 3b.

This mirrors the cost check, which judges only an update that touches the cost (see
[Persisted Cost Basis](../wac/persisted_cost_basis.md#the-batchs-required-cost-check)).

---

## 💲 Rule 12b: a cost basis sent without a mode

Rule 12b reads `cost_basis_set`: whether the request sets a non-null `cost_basis_override`.

- The create passes it from `TXCreateItem.validate_transaction_rules`, the update from
  `_validate_updated_final_state()`.
- `_promoted_state_issues()` leaves it false: a promote's resolved cost basis has its own check
  (`_resolved_cost_issues()`, see [Request shape](../split_promote.md#promote-request-shape)).

Where `cost_basis_allowed()` is false, the cost basis is refused with `costBasisNotAllowed`, params `{type, qty}`.
That includes an `ADJUSTMENT` taking units out: it has no value (see
[Split & Promote](../split_promote.md#transfer-giving-leg)), and every engine ignores a cost basis an older row of that
kind still stores (`FifoInputTransaction.from_transaction()`).

Rule 12b is rule 12's `elif`: a request that names a mode gets `costBasisModeIncompatible` alone. It judges only a cost
basis the request sets:

- never one the row already stores: a notes-only edit of an older row carrying a stray one commits and keeps it;
- never an explicit `null`.

Run the tests from the repository root (`TestN78*`):

```bash
./dev.py test services transaction-cost-basis-rule
```

---

## 🧾 How a rule error reaches the client

A create meets its business rules at the lenient parse (`_parse_lenient()`, `transaction_batch_stages.py`).
`TXCreateItem` raises a lone business-rule error as it is, and packs several into `multipleBusinessRuleErrors`, which
the parse unpacks into one issue each. An update's and a promote's rule errors, raised after the parse, already carry
their context.

The parse takes each issue's `params` from `error_params()` and an error's `field` from `loc_to_field()` (a packed
sub-error has none). Both live in `backend/app/utils/pydantic_errors.py`, the one home of the rule.
`BRIMProvider._create_transaction()` (`services/brim/brim_provider.py`) shares it, so a row the import's parse refuses
and the same row the batch refuses carry the same `field` and `params`.

`params` is a copy of the error's context when every value is plain data (`PLAIN_PARAM_TYPES`: str, int, float, bool
or `None`), `null` otherwise, whatever the error. That holds for each error, one by one:

- a lone business rule: `{type}`, `{type, qty}`;
- each sub-error of a packed one;
- a field's error, so the app's message can name the limit.

| Error | `params` |
|-------|----------|
| `string_too_long` on a description | `{max_length: 500}` (the app reads it as `transactions.pydantic.stringTooLong`, in `resolveValidationMessage.ts`) |
| `greater_than` on an id | `{gt: 0}` |
| `greater_than_equal` on an update's `asset_event_id` | `{ge: 0}` |
| A date's parsing error | pydantic's `{error: <text>}` |
| `model_type` | `{class_name}` |
| `value_error` (its context holds the exception itself), a bound held as a `Decimal`, an error without context (`missing`, `extra_forbidden`, `string_type`) | `null` |

---

## 💬 Messages

The frontend reads the two cost-basis codes as `transactions.errors.costBasisNotAllowed` and
`transactions.errors.costBasisModeIncompatible`: messages that name the type and leave `qty` out.

`TestN78TheMessages` (`test_transaction_cost_basis_rule.py`) holds every business-rule code of
`backend/app/schemas/transactions/transactions.py` to a message in English, Italian, French and Spanish. It reads the
literal first argument of each `PydanticCustomError`, the `multipleBusinessRuleErrors` wrapper aside.
