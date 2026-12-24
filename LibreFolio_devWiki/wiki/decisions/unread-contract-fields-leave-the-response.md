---
title: "A response field nobody reads leaves the response; the figure behind it stays"
category: decision
status: resolved
date: 2026-12-15
tags: [api, contract, openapi, pydantic, breaking-change, cleanup, release-1.5]
related:
  - decisions/api-routes-removed-without-deprecation
  - problems/excluded-required-field-model-cannot-reread-itself
  - problems/brlistresponse-contract-drift
  - problems/exact-key-tests-break-when-response-gains-a-field
  - sources/release15-contract-fields-and-defects
---

# Decision: response fields without a reader are removed

## Context

[[decisions/api-routes-removed-without-deprecation]] cleaned the routes. The same had happened to fields: an inventory
of every response model against the app's code found several hundred fields that no screen, no AI Export and no test
used. Each one is a promise: it must be computed, documented, kept stable, and it makes a reader of the code believe
that something depends on it.

A field without a reader is not always waste, though. Some of them were useful figures that had never been shown.

## Decision

Every field got one of four verdicts (the developer's rules, 14 and 15/12/2026):

1. **Remove** an internal rule, a piece of metadata or a duplicate nobody reads.
2. **Connect** information that helps the user: it gets a place on screen instead of leaving. Examples: the days with
   no exchange rate, and why a broker report failed to import.
3. **Give to the AI Export** a fact that explains a figure to a model.
4. **Keep**, with the reason written down.

An **echo of the request** is removed: the caller knows what it asked. The exceptions are values the server may change
(a page size, the date a figure really refers to).

Two things are *not* touched by a removal: the calculation (the field leaves the response, not the engine), and the
models of files on disk (a YAML catalogue has its own model, apart from the one that is answered).

### Who counts as a reader

- A screen, a store, the AI Export, an outside program documented in the guide.
- **A test that uses the field as proof of what the service did** (which broker a cost came from, which fields an
  update changed). Removing it would take away the only check of the behaviour.
- Not a test that compares the list of keys: it checks the contract with itself.

### How a field leaves

Either it goes from the model, or, when the code still needs it inside, it becomes
`X | None = Field(default=None, exclude=True)`. Never `exclude=True` on a required field:
[[problems/excluded-required-field-model-cannot-reread-itself]].

## Consequences

- Each area has a line under ⚠️ Breaking changes naming the fields, with no deprecation period.
- Two copies of one rule came to light. The table «which event type goes with which transaction type» existed on the
  server and, different, in the browser: the browser's offered pairs that nothing else accepted. It now reads the
  server's (`EVENT_TYPE_METADATA.compatible_tx_types`).
- **Decided, not built yet:** a permanent check that stops a new field without a reader. Until it exists the inventory
  can only be redone by hand.

Source: [[sources/release15-contract-fields-and-defects]].

## Source files

| Role | Path |
|------|------|
| Response models | `backend/app/schemas/` |
| Gate on excluded fields | `backend/test_scripts/test_schemas/test_excluded_fields_gate.py` |
| What each area no longer answers | `backend/test_scripts/test_schemas/test_portfolio_contract_fields.py`, `backend/test_scripts/test_schemas/test_asset_contract_fields.py`, `backend/test_scripts/test_schemas/test_tx_contract_fields.py`, `backend/test_scripts/test_schemas/test_admin_contract_fields.py`, `backend/test_scripts/test_schemas/test_account_contract_fields.py` |
| Event types and their transaction types | `backend/app/schemas/transactions/type_metadata.py`, `frontend/src/lib/features/transactions/transactionTypeStore.ts` |
| Breaking changes, field by field | `CHANGELOG.md` |
