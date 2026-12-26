---
title: "Transaction batch pipeline — `execute_batch` as an orchestrator over ordered stages"
category: entity
type: service
tags: [backend, transactions, batch-pipeline, validate, commit, wac, balance, architecture]
related: [decisions/unified-batch-pipeline, decisions/batch-only-split-promote, decisions/multi-broker-atomic-tx, decisions/end-of-day-balance-check, decisions/wac-inline-validate-commit, features/F-046, problems/pydantic-422-preemption, sources/phase00-transaction-batch-refactor-2026-09]
---

# Transaction batch pipeline

## Role
The one code path behind `POST /transactions/validate` and `POST /transactions/commit`
([[decisions/unified-batch-pipeline]]): it parses a mixed batch of creates, updates, deletes, splits and promotes,
applies them in a fixed order inside the caller's session, recomputes WAC and FX issues, validates cost bases and the
end-of-day balance replay, and builds the response. Since 2026-09-11 (SP16) `TransactionService.execute_batch()` is a
~50-line orchestrator; the work lives in named stages.

## Location
- `backend/app/services/transactions/transaction_service.py` — `execute_batch()` (the orchestrator)
- `backend/app/services/transactions/transaction_batch_context.py` — `TransactionBatchContext` (`from_inputs()`), the state the
  stages share; `BalanceValidationError`
- `backend/app/services/transactions/transaction_batch_stages.py`, `backend/app/services/transactions/batch_edits.py`, `backend/app/services/transactions/batch_creates.py`, `backend/app/services/transactions/batch_costs.py` — the stages, by theme (split in 1.3)

## Key Interfaces — the order
`parse_inputs` (lenient per-row parse, original indices kept — [[problems/pydantic-422-preemption]]) →
`check_decimal_limits` → `check_dates` → `check_cost_basis_sign` →
`preload_and_authorize` (EDITOR access; it, a decimal past its column or a date outside its bounds ends the batch
early) → `apply_deletes` → `apply_splits` → `apply_updates` → `validate_updated_pairs` → `warn_inverted_updated_pairs`
→ `apply_creates` → `apply_promotes` → `resolve_create_links` → `link_charges` → `compute_wac_and_fx_issues` → `validate_cost_basis` →
`validate_balances` → `finalize_response`.

The docstring states it in one line: *parse → decimal limits → dates → cost basis sign → access → delete → split →
update → create → promote → link → charge links → WAC → cost basis → balance replay → response*. (2026-11-07 lint: the three checks
before the access — W-B58 decimal limits, N74 dates, J-60 cost-basis sign — and `warn_inverted_updated_pairs` were added
in 1.3 after this page was written; a negative cost basis does not stop the batch.)

## Design Notes
- **The caller owns the database transaction.** The stages never commit, roll back or begin (nested) transactions;
  `commit=True/False` selects only the response semantics (`committed`, `success`, `simulated`, `success_count`).
- **Invariants kept by SP16**: the order of issues and results, multi-broker atomicity
  ([[decisions/multi-broker-atomic-tx]]), link UUIDs and pair symmetry, the WAC and balance replay, and the response
  flags. Characterisation tests were written before the extraction; no API, schema, policy or frontend change.
- Since 2026-10-07 the WAC stage reads the single average-cost function
  ([[decisions/financial-math-single-average-cost]]); the cost-basis stage skips Auto rows (backlog P-1).
- Since plan 40 (2026-10-09, train 28) the WAC stage averages a TRANSFER's receiving side on its partner's broker as
  the units left ([[decisions/transfer-auto-cost-from-sending-broker]]), and the cost-basis stage checks the receiving
  side of a promote too ([[problems/promote-skipped-cost-basis-check]]).
- Since lot 42 (train 34) `apply_promotes` validates the two rows in their promoted state with the business rules of
  creates and updates (`_promoted_state_issues`) — [[decisions/promote-respects-asset-event-link]] — and `_validate_linked_pair`
  checks a TRANSFER pair's asset and quantities — [[decisions/transfer-pair-same-asset-opposite-quantity]].
- Since 1.4 (project 66, R1–R5, 17/11/2026) `link_charges` (`services/transactions/charges.py`) resolves the
  `parent_ref` of creates and updates and writes `parent_transaction_id` once every row exists, judging each link on
  the batch's final state (rule 7). It runs after the pair links because updates run before creates. It refuses a
  deleted parent that keeps charges (`chargesDeleteIncomplete`) and a saved row promoted into a pair that keeps charges
  (`chargesBlockParentType`); `/validate` never returns new ids, so refusals name rows by index and `ref`. R0
  (`9fb24b3a2`): `_validate_linked_pair` refuses a `link_uuid` group of two rows of the same non-pair type
  (`pairTypeNotLinkable`) — [[decisions/linked-charges-child-to-parent]], [[sources/project66-linked-charges-2026-11]].

- Since 1.5 `check_decimal_limits` counts significant digits and digits before the point, no longer decimals
  ([[decisions/numbers-limited-by-significant-digits]]), and `apply_updates` reads the note and the tags through
  `model_fields_set`: left out means unchanged, sent empty means cleared
  ([[problems/emptied-note-and-tags-came-back]]).

## History
- 2026-04-29: unified validate/commit pipeline ([[decisions/unified-batch-pipeline]]).
- 2026-09-11 (`fa1a2db04`): SP16 decomposition — [[sources/phase00-transaction-batch-refactor-2026-09]].
- 2026-11-17 (`dd3aca6d2`, `32c94b4ee`): the `link_charges` stage, project 66.

## Source files

| Role | Path |
|------|------|
| Orchestrator `execute_batch` | `backend/app/services/transactions/transaction_service.py` |
| Shared context | `backend/app/services/transactions/transaction_batch_context.py` |
| Stages | `backend/app/services/transactions/transaction_batch_stages.py`, `backend/app/services/transactions/batch_edits.py`, `backend/app/services/transactions/batch_creates.py`, `backend/app/services/transactions/batch_costs.py` |
| Service tests | `backend/test_scripts/test_services/test_transaction_service.py` |
| Validate API tests | `backend/test_scripts/test_api/test_transactions_validate.py` |
| Developer doc (service) | `mkdocs_src/docs/developer/backend/transactions/service/index.md` |
| Developer doc (balance validation) | `mkdocs_src/docs/developer/backend/transactions/balance_validation.md` |
| Linked charges stage | `backend/app/services/transactions/charges.py` |
