---
title: "Splitting an imported row: the legs always add up to the row — the user names the charges, the trade leg is the remainder (B5-lite, no generic leg editor)"
category: decision
status: accepted
date: 2026-08-08
tags: [frontend, import, brim, credit-agricole, bonds, accrued-interest, fees, fixed-point, beta-testing, release-1.1]
related:
  - decisions/credit-agricole-securities-only-cash-neutral-brim
  - decisions/asset-identity-quoted-code-leads
  - features/F-049
  - entities/import-wizard-modal
  - sources/beta-testing-2026-08-05
---

# Decision: a split can only move money between its own legs

## Context

A bank statement often gives one amount for something that happened in several pieces. The beta test's Crédit
Agricole export debited a secondary-market bond purchase as a single figure: clean price, accrued interest and
commissions together ([[sources/beta-testing-2026-08-05]], finding B2). The importer cannot invent the breakdown,
but the user has it on the contract note.

The importer already emitted several transactions from one row (fee and tax legs, the counter-entries of the
*Deposito Titoli* layout — replaced on 2026-10-28 by the report set, [[decisions/credit-agricole-securities-only-cash-neutral-brim]]).
What was missing was a split **driven by the user**: the repair step edited one row as one
transaction, with no cash field and no extra leg.

## Decision

**08/08/2026, the developer**: no generic leg editor. Whoever needs to add more does it in the **bulk transaction
editor**, which already exists and is the place for free editing. Instead, **B5-lite**: where the importer sees that
cash and nominal disagree, it offers to split *that* row, and nothing else.

The first reading of B5-lite was wrong. The plan concluded that the split was not feasible, because the measured gap
(cash minus nominal) is not the accrued interest: one bond was bought below par, so its gap was negative. The
developer corrected the premise:

> «lo split se viene fatto è valido solo se la somma degli importi delle transazioni è pari al valore della
> transazione; il fatto che sia sotto o sopra la pari non c'entra»

So the **only invariant is: the sum of the legs equals the row's amount.** The user types the figures they can read on
the contract note, and the trade leg is whatever is left: the residual is zero by construction, and nothing has to be
deduced. The gap only decides when the question is asked.

## What the code does today

- `splitRowCharges.ts` (shipped in `ca69c1a25`, 12/08/2026; the plan's first form, `splitRowAmount`, had two fixed
  legs): the user lists the charges they can name, and the trade leg is the remainder. The user can only move money
  **between** legs, never into or out of the import. On a purchase the trade leg is smaller than the row; on a sale
  the credit is already net, so the trade leg is larger.
  *2026-11-20 (project 66, P1b):* the FEE/TAX legs of the split are born linked to the trade leg (`splitLegRows` in
  `importChargeNames.ts`). Danske Bank now splits a commission by itself when quantity × price explains the sum (P2c);
  the hint stays only when it does not — [[decisions/linked-charge-import-linking]].
- The repair step (`FixFlaggedStep.svelte`) offers three kinds of charge — fee, tax, accrued interest — and books a tax
  as `TAX` and the other two as `FEE`.
- **Accrued interest is a `FEE`, not an `INTEREST`**: an `INTEREST` row must carry positive cash
  (`backend/app/schemas/transactions/transactions.py`), and accrued interest paid on a purchase is cash out. It is also not part of
  the cost of the security, since it comes back with the first gross coupon, so it must stay out of the FIFO cost
  basis, which is where `FEE` keeps it.
- Amounts are subtracted in **fixed point**: in floating point `50683.13 - 50018.11` is `665.0199999999968`, and a leg
  that does not recompose the statement is exactly what the function exists to prevent.
  *Since 1.5* the subtraction works on the exact text (`BigInt`), with no limit on the decimals, and is declared as a
  frontend exception to «one home for financial math»: the remainder changes while the user types.
- The importers give **hints read from the file** (`split_suggestions`, Crédit Agricole and Danske Bank). The most
  important prevents a real error: when the file already records charge rows near the trade date, splitting them out
  of the trade again would count them twice. *Since 1.5* each hint has a code, so it is read in the interface's language
  ([[concepts/brim-texts-translated-by-code]]).
- The cash-versus-nominal finding moved from a notice to a **warning on the `BUY`'s cash field**: a finding the user can
  resolve belongs where it is resolved.

## Why not a generic editor

| | Generic leg editor | Charges plus remainder |
|---|---|---|
| Residual to balance by hand | possible | zero by construction |
| Can drift from the statement | yes | no |
| Cost | a new editor inside the wizard | one panel on the repair step |
| Free editing | duplicated | left to the bulk editor |

## Source files

| Role | Path |
|------|------|
| Split arithmetic | `frontend/src/lib/features/transactions/import/splitRowCharges.ts` |
| Split tests | `frontend/src/lib/features/transactions/import/splitRowCharges.test.ts` |
| Repair step | `frontend/src/lib/features/transactions/import/FixFlaggedStep.svelte` |
| Hints, Crédit Agricole (since plugin 2.0.0, `d0be8c7f2`) | `backend/app/services/brim_providers/broker_credit_agricole/_booking.py` |
| Hints, Danske Bank | `backend/app/services/brim_providers/broker_danske_bank/_parse.py` |
| `INTEREST` cash rule | `backend/app/schemas/transactions/transactions.py` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/phases/Phase_1.1-1.2/06_betaTestingReportAndFixing/plan-phase00BrimCreditAgricoleTrades.prompt.md` |
