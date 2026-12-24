---
title: "Report sets: the opening balance may be computed from the account rows, and says so"
category: decision
status: resolved
date: 2026-12-15
tags: [backend, brim, import, report-sets, credit-agricole, gap-fix, cash, release-1.5]
related:
  - decisions/brim-report-sets
  - decisions/credit-agricole-securities-only-cash-neutral-brim
  - features/F-103
  - sources/release15-imports-and-transactions
---

# Decision: a computed opening balance

## Context

A report set corrects LibreFolio's cash on the bank's own balances ([[decisions/brim-report-sets]]). The correction
needs a balance **before** the first imported row. Crédit Agricole's account export does not always have one: the first
balance it states can come after the first movements, and then the import stopped with an error.

The two exports also reach back by different amounts, the account about two years and the securities much more. For
the older years there are purchases and coupons, but no cash at all.

## Options for the years without an account

1. **One reconstructed deposit** at the start, large enough to pay for everything. A single invented number, dated
   years before anybody knows it was true.
2. **Neutral cash row by row**: a deposit of the same amount just before each purchase, a withdrawal after each sale;
   coupons are real money and stay. Chosen: the cash never goes below zero and never claims anything else.
3. **Only the positions held** on the day of the first balance. Simple, but it loses the closed positions, the coupons
   and the dates of the lots.

The model of option 2 is described in [[decisions/credit-agricole-securities-only-cash-neutral-brim]].

## Decision

The opening is **computed** at the eve of the first day the account export covers: the first stated balance less the
account rows between the two days. The parse says it, with the warning `opening_balance_computed`: day, amount, the
balance it starts from, and which days in between no file covers (they count as days without movements). It is a figure
to check, not a statement.

It is **not** computed when it would rest on a guess: an amount in between that cannot be read, another balance of the
bank inside the stretch, or a securities row with money, and no account row, on one of the uncovered days.

### A pair that straddles the opening

A purchase can be ordered before the opening day and debited after it. The app records it on the order's date, so the
opening correction (the balance less that pair) came *after* the purchase: for a few days the cash was negative, and
**Save All** refused the import. The correction is now dated at the **oldest order date among the pairs that
straddle** the opening (`_opening_day`). The balance does not change, because the account shows no row in between. The
correction of a hole between two exports follows the same rule.

### Importing again later

- Rows made without the account, on days an earlier import already covers with it, are listed and never selected
  (`represented_indexes`).
- A computed opening that falls before the saved history is dropped, and the first balance the bank stated takes its
  place as the correction (`corrects_if_opening_dropped`).
- When the new file covers days that were imported *without* the account, the warning `covers_no_account_rows` says to
  delete that broker's imported transactions and import all the files together. There is no way to repair it row by
  row: the correction already saved contains the earlier cash as one sum.

## Known limits

- A hole between two exports filled by a file loaded **after** the later one stays closed by its correction.
- An account export that states no balance and lies inside a hole gives no truth point.

## Source files

| Role | Path |
|------|------|
| Opening, holes, straddling pairs | `backend/app/services/brim_providers/broker_credit_agricole/_report_set.py` |
| The warning and the truth points | `backend/app/services/brim_providers/broker_credit_agricole/_combined.py` |
| History start, represented rows | `backend/app/services/brim/brim_report_sets.py` |
| Tests | `backend/test_scripts/test_services/test_brim_report_sets.py` |
| Developer guide, with every case | `mkdocs_src/docs/developer/backend/brim/credit_agricole/pairing_and_balances.md` |
