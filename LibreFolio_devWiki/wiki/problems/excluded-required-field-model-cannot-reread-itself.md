---
title: "A required field with exclude=True: the model can no longer read its own answer"
category: problem
status: resolved
date: 2026-12-16
tags: [backend, pydantic, api, contract, tools, testing, release-1.5]
related:
  - decisions/unread-contract-fields-leave-the-response
  - sources/release15-contract-fields-and-defects
---

# Problem: excluded but still required

## Symptom

After unread fields were taken off the Tool diagnostics answer, code that validated the answer with the same model
failed: `ToolDiagnosticsResponse.model_validate(answer)` said that a field was missing. The route itself answered 200,
and the tests of the change were green.

## Root cause

In Pydantic `exclude=True` acts only on writing. The field disappears from `model_dump()` but stays **required** on
reading. So `Model.model_validate(answer.model_dump(mode="json"))` fails for every model that has one, and nothing
says so where the field is declared.

A related trap is inheritance: a field declared by a base that publishes it must be declared again, excluded, in the
child. Excluding it in a sibling changes nothing.

## Solution

- The field gets a default: `X | None = Field(default=None, exclude=True)`. Where the input needs it required, the
  input has a model of its own that no answer reuses.
- A gate walks every model of `backend.app.schemas` and every model a route answers with or receives, nested ones
  included, and refuses an excluded field without a default. Its list of exceptions is empty.

## Prevention

When a field leaves a response, test the **round trip** (dump, then validate), not only the absence of the key.

## Source files

| Role | Path |
|------|------|
| Gate | `backend/test_scripts/test_schemas/test_excluded_fields_gate.py` |
| Tool diagnostics models | `backend/app/schemas/tools.py` |
| Test of the round trip | `backend/test_scripts/test_schemas/test_tools_schemas.py` |
