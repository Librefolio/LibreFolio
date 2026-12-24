---
title: "A cost basis typed as a total was refused: the division was done in floating point"
category: problem
status: resolved
date: 2026-12-14
tags: [frontend, transactions, cost-basis, wac, decimal, float, release-1.5]
related:
  - decisions/numbers-limited-by-significant-digits
  - concepts/compact-numbers-in-tables-full-in-copy
  - features/F-048
  - sources/release15-imports-and-transactions
---

# Problem: the cost basis typed as a total

## Symptom

The transaction form lets the cost of incoming units be typed per unit or as a total. Many totals could not be saved:
100 for 3 units was refused with «too many digits», on a number the user had never typed.

## Root cause

The cost is stored per unit, so the form divided the total by the quantity in JavaScript numbers: 100 / 3 is
`33.333333333333336`, seventeen digits, two more than a column keeps. The check of the backend was right; the value it
checked was made by the form.

Two neighbours of the same code came out while it was fixed:

- opening the field and leaving it rewrote the value, because the round trip per unit → total → per unit does not
  close; the form now remembers the total that was typed;
- opened from the bulk editor, the cost preview could show another row's average. It took the first result of the same
  operation, while the answer has one per row: a result is now matched on operation **and** position
  (`isMyRow` in `txFormValidate.svelte.ts`).

## Solution

`perUnitFromTotal()` and `totalFromPerUnit()` divide and multiply whole numbers (`BigInt` coefficients and scales) and
round once, half-even, at the 15th significant digit: the rounding the backend applies to the values it computes. The
function is declared as a frontend exception to «one home for financial math», because the user sees it change while
typing.

## Prevention

- A value that will be sent is never produced by a JavaScript division. For what is only shown, `floatDecimalText()`
  removes the noise.
- When a batch answer has one entry per row, match all the keys of the entry; «the first one of this kind» works until
  there are two.

## Source files

| Role | Path |
|------|------|
| Exact division | `frontend/src/lib/features/transactions/form/txTradeAmount.ts` |
| The cost field | `frontend/src/lib/features/transactions/wac/WacPreviewSection.svelte` |
| Matching the row's result | `frontend/src/lib/features/transactions/form/txFormValidate.svelte.ts` |
| Backend twin (amount and unit price) | `backend/app/services/financial_math/trade_amount.py` |
