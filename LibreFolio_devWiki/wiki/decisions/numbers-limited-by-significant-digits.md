---
title: "A stored number is limited by its 15 significant digits, never by its decimal places"
category: decision
status: resolved
date: 2026-12-15
tags: [backend, frontend, decimal, precision, sqlite, transactions, brim, prices, release-1.5]
related:
  - concepts/compact-numbers-in-tables-full-in-copy
  - concepts/safe-decimal-pattern
  - problems/cost-basis-from-total-refused-by-float-digits
  - problems/equal-closes-read-back-alike-through-realdecimal
  - decisions/split-ratio-suggested-as-the-file-implies
  - sources/release15-imports-and-transactions
---

# Decision: 15 significant digits, no cap on decimals

## Context

Until 1.4 every numeric column had two limits. One is real: SQLite keeps a `NUMERIC` value as a double, and a double
gives back at most **15 significant digits**. The other came only from the SQL declaration: 6 decimals for an amount,
10 or 12 for a quantity, a rate or a price. A value with more decimals was refused, or cut when a program wrote it.

The second limit protected nothing and refused good data. A crypto exchange charges fees such as 0.02600996 EUR: eight
decimals where the column declared six, but only seven significant digits, well inside what a double keeps. The import
showed the row, and **Save All** refused it.

## Options

1. **A higher cap, 18 decimals.** It only moves the problem: some coin will have a smaller unit.
2. **Store exact text instead of a double.** No limit at all, but a migration of every number of every installation,
   and sums in SQL would no longer work on the column.
3. **Drop the decimal cap, keep the digits.** Chosen by the developer (15/12/2026).

## Decision

A value keeps as many decimals as it has. What limits it is:

| Limit | Value |
|---|---|
| Significant digits | 15, for every `RealDecimal` column |
| Digits before the point | unchanged: 15 for a quantity or an amount, elsewhere what the column declares |
| Smallest value | 1E-100, the bound of the API itself |

What happens to a sixteenth digit depends on **who wrote the number**:

| Origin | What happens | Why |
|---|---|---|
| Typed by the user | refused, `significantDigitsExceeded` | they can correct it, and must know |
| Read from a broker's file | rounded half-even at parse, with the `values_rounded` warning listing the rows | the user did not write it and cannot fix the file |
| Pasted in a data editor | rounded, and counted in the status bar | same reason, many rows at once |
| Given by a price or rate provider | truncated | a new sync must find the same value it stored |
| Computed by the app | rounded half-even | no direction is favoured |

No schema change was needed: `RealDecimal` writes the same double as before and now reads it back whole, instead of
quantizing it to the declared scale. The scale left in `NUMERIC(p, s)` is a label. A value with fewer than 6 decimals
is still padded to 6 when read (`READ_MIN_SCALE`).

## Consequences

- The validation code `decimalPlacesExceeded` and `max_decimal_places` in an event's refusal left the API: a line under
  ⚠️ Breaking changes.
- Rates that had been cut to 10 decimals are written again, once, by the first sync after the update. Restoring an
  older backup may say that the control totals changed: the totals are computed on the longer values.
- Tables could no longer print «all the decimals»: that is why
  [[concepts/compact-numbers-in-tables-full-in-copy]] was decided the same day.
- A form control may still have its own cap for its own reason (`ExactDecimalInput` with `maxFractionDigits`): that is
  a rule of the field, not of the column.

## Source files

| Role | Path |
|------|------|
| The limits and the three roundings | `backend/app/db/precision.py` |
| The column type | `backend/app/db/real_decimal.py` |
| `values_rounded` | `backend/app/services/brim/parsing.py` |
| Refusal codes | `backend/app/schemas/transactions/batch.py` |
| Digit counting and rounding in the browser | `frontend/src/lib/utils/core/parseDecimalInput.ts` |
| Developer guide, rates | `mkdocs_src/docs/developer/backend/fx/configuration/storable-rates.md` |
| Developer guide, prices | `mkdocs_src/docs/developer/backend/assets/architecture/price-writes.md` |
