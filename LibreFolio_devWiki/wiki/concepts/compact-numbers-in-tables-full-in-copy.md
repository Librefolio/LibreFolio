---
title: "Tables show a compact number, the copy and the details give every digit"
category: concept
date: 2026-12-15
tags: [frontend, tables, decimal, formatting, clipboard, ux, release-1.5]
related:
  - decisions/numbers-limited-by-significant-digits
  - concepts/safe-decimal-pattern
  - features/F-047
  - features/F-048
---

# Concept: compact in the table, whole in the copy

## Definition

Since a value may have any number of decimals ([[decisions/numbers-limited-by-significant-digits]]), a table that
printed them all would be unreadable, and one that cut them would hide data. So the two needs are separated (the
developer, 15/12/2026):

- **a table cell** shows 2 decimals, or the first 2 significant digits when the number is below 1 — `12.345` → `12.35`,
  `0.02600996` → `0.026`, `0.0995` → `0.10`;
- **the detail** (a tooltip, a compare window, an edit field, an import notice) shows every digit, never an exponent;
- **«Copy cell» and «Copy rows»** give the whole value, not what is on the screen.

An amount uses the decimals of its currency in place of 2: none for the yen, three for the Kuwaiti dinar.

## How it works

- `compactDecimalText()` works on the **decimal text** the API sends, not on a float, and rounds half-up like every
  other number on screen. The stored value is rounded half-even, elsewhere: the two never meet.
- The cell carries the whole value in `data-copy-text`; `rowCopyText.ts` reads that attribute first and falls back to
  the visible text. A formatter that shortens a number and forgets the attribute makes the copy lose digits silently.
- A column that declares `alignDecimals` pads its numbers to the longest compact form **of the visible page**, so the
  decimal points line up. Numbers below 1 do not count and are not padded, or one tiny quantity would give six
  decimals to the whole column.
- A figure that is already a double (a sum made in the browser, a chart point) goes through `floatDecimalText()`
  first: it writes `1e-7` as `0.0000001` and drops the noise after the 15th digit (`0.1 + 0.2` → `0.3`).

## Where it applies

The transaction list, the bulk editor, the import's review and duplicate tables, the assets, rates, lots and exposure
tables, the planner's result. Not the split ratio, which is always shown exact: there a rounded figure would hide the
very thing the user must check ([[decisions/split-ratio-suggested-as-the-file-implies]]).

## Source files

| Role | Path |
|------|------|
| Compact, exact and aligned text | `frontend/src/lib/utils/core/formatFixed.ts` |
| Amounts, with the currency's decimals | `frontend/src/lib/utils/currency/currencyFormat.ts` |
| Quantities | `frontend/src/lib/utils/core/quantityHtml.ts` |
| What a copy takes from a cell | `frontend/src/lib/components/table/rowCopyText.ts` |
| `alignDecimals` on a column | `frontend/src/lib/components/table/types.ts` |
| Tests | `frontend/src/lib/components/table/DataTable.alignDecimals.test.ts`, `frontend/src/lib/components/table/DataTable.copyRows.test.ts` |
