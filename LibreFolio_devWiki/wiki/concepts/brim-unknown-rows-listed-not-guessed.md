---
title: "BRIM: unknown rows are listed, never guessed — a real file teaches the importer"
category: concept
date: 2026-12-10
tags: [backend, brim, import, row-skips, notices, report-issue, signs, release-1.4]
related:
  - decisions/brim-tax-refund-is-interest
  - decisions/brim-maturity-labels-by-data-origin
  - decisions/brim-file-time-zone-unknown
  - decisions/broker-new-export-same-plugin
  - concepts/brim-texts-translated-by-code
  - concepts/import-todo-signals
  - features/F-013
  - sources/release14-broker-imports
  - sources/release15-imports-and-transactions
  - problems/broker-number-with-two-separators-misread
---

# Concept: unknown rows are listed, not guessed

## Definition

An importer imports only what it knows the meaning of. A row it does not know — a type never seen, a sign that does
not fit the type, a number it cannot read for sure — is **left out and listed** in a warning that carries
`context.report_issue = True`, so the wizard shows the link «open an issue on GitHub» under it. The user's real file
then becomes the specification: «a real file teaches the importer» (the Deblock line of the 1.4 CHANGELOG).

The principle is the developer's (19/10/2026, rule 10 of the `brim-plugin` skill: «known rows quietly, unknown rows
loudly»). Release 1.4 applied it to every new importer from its first version, and sharpened three corners of it.

```mermaid
flowchart TD
  R[row of the file] --> K{meaning known?}
  K -->|yes, imported| T[transactions]
  K -->|yes, safe to drop<br/>total, pair of internal transfers,<br/>duplicate, zero cash| Q[left out quietly<br/>one log line per reason]
  K -->|yes, dropped on purpose<br/>tax refund, other account,<br/>not settled, staking move| I[info note, 4 languages<br/>no issue link]
  K -->|no: type, sign, number| W[rows_not_recognized /<br/>rows_unreadable<br/>+ issue link]
```

## Where it applies

- **The shared helper** `_brim_io.RowSkips`: `skips.unknown(line, row, reason)` and `skips.unreadable(...)` give the
  two shared warnings `rows_not_recognized` and `rows_unreadable`, worded in four languages, with a «Reason» column.
  `backend/test_scripts/test_external/test_brim_row_skips.py` classifies **every** registered plugin: either in
  `ROW_SKIPS_BY_PLUGIN` (with an unknown and an unreadable row to build) or in `ROW_SKIPS_PENDING` (beta plugins,
  still plain strings). On `dev_release2` (10/12/2026) 18 plugins are pending; Trade Republic, XTB, Deblock and
  Intesa moved to the shared notices in 1.4.
- **Never «deposit or withdrawal by the sign».** Trade Republic's export has dozens of types known only from
  third-party importers (corporate actions, Saveback, gifts, German tax types…). Portfolio Performance books an
  unknown type by its sign; LibreFolio does not: those rows are `RowSkips.unknown` until a real export shows them
  (`_transactions_export.py`, lane 73).
- **Signs are read, never flipped** (XTB lot 83-B, 24/11/2026). XTB 1.x forced each type's sign with `abs()`: a
  negative interest correction became more interest, a refunded withholding became a tax. Since 2.1.0 the cash is the
  `Amount` as written; `CASH_SIGN` says the sign each type must have; a tax with the other sign is a refund
  ([[decisions/brim-tax-refund-is-interest]]), any other mismatch is `rows_not_recognized` with the reason («dividend
  with a negative amount»). A BUY or SELL of 0 is unknown; a cash row of 0 moves nothing and is dropped quietly.
- **A first version built without a real file** (Deblock, 01/12/2026). Only the header and the row types were
  transcribed by the developer; the plugin imports the two types seen (crypto deposit, fiat→coin «onramp» buy) and
  lists every other one (withdrawals, sales, Kamino staking, metals, a fee in another currency). Numbers with a comma
  are `unreadable`, not parsed: the decimal separator has not been seen yet. Its assumptions are written in the
  plugin's docstring, to be checked on the first real file.
- **An unpaired internal move is unknown.** XTB's sub-account transfers come as +X / −X pairs within 2 seconds: a pair
  is a known zero-sum move (quiet), a half without its opposite is `rows_not_recognized`.
- **Known on purpose ≠ unknown.** A rule the plugin applies deliberately gets an `info` note **without** the issue
  link, in the four languages: Trade Republic's rows of another account (`account_type` ≠ `DEFAULT`, e.g. a child's
  JUNIOR depot — export it from its own login), Revolut X's Stake/Unstake rows, rows near midnight, tax refunds.
- **A partial truth is worse than a gap.** Investimental's order whose start is not in the file is **skipped with a
  warning** giving what the file shows, rather than imported with the visible part: «a missing order is noticed, a
  wrong amount on a row that looks right is not» (the consultant's choice (a), lane 66 INV-1) —
  [[problems/investimental-only-last-fill-imported]].

## Since 1.5: the beta importers too

In October the rule had been limited to the stable importers. On 15/12/2026 the developer extended it: a beta importer
leaves out a row it cannot import safely, imports the others, and **invites the user to open an issue**, because that is
how it stops being beta.

- `BRIMProvider.is_beta` marks 21 plugins, the same the user guide labels 🧪 Beta (a test reads both).
- A beta plugin writes its notices like a stable one. `parsing._mark_beta` adds `beta: True` to those that ask for a
  report, in one place, and the wizard then links a form of its own (`beta_importer_problem.yml`). The link carries the
  importer and the notice code, nothing of the file.
- Three guesses became unknown rows: **an amount with no currency** (the broker's home currency used to be assumed); **an
  amount whose sign its type cannot have**, once fees are ruled out as the reason (`cash_sign_fits`); **one coin swapped
  for another** (Coinbase's *Convert*, Delta's crypto trades), which had been imported as a buy paid with cash
  that never moved, or as half an adjustment.
- In `test_brim_row_skips.py` only the Generic CSV is still outside `RowSkips`: it writes coded notices of its own
  (`generic_*`), since its rows come from the user and not from a broker.

## Gaps seen on 10/12/2026

> *2026-12-24:* both closed in 1.5. Revolut's crypto branch uses `RowSkips` since 1.5.1, Investimental since 1.3.1.

- Revolut has no label since 01/12/2026, but its **crypto branch** (where Revolut X lives) still writes
  `unsupported crypto type '…', skipping` as a plain string for Send, Receive and other types; only the invest branch
  uses `RowSkips`. Rule 10 says leaving the beta means adopting `RowSkips`.
- Investimental is still in `ROW_SKIPS_PENDING` (beta).

## Source files

| Role | Path |
|------|------|
| Shared helper `RowSkips` | `backend/app/services/brim_providers/_brim_io.py` |
| Contract over every plugin | `backend/test_scripts/test_external/test_brim_row_skips.py` |
| Rule 10 (plugin authors) | `.claude/skills/brim-plugin/SKILL.md` |
| Beta mark on the notices | `backend/app/services/brim/parsing.py` |
| The wizard's links | `frontend/src/lib/features/transactions/import/BrimNoticeList.svelte` |
| Beta importers' tests | `backend/test_scripts/test_external/test_brim_beta_importers.py` |
| Developer guide, import rules | `mkdocs_src/docs/developer/architecture/patterns/brim_plugin_guide/import_rules.md` |
| Trade Republic | `backend/app/services/brim_providers/broker_traderepublic/_transactions_export.py` |
| XTB (`CASH_SIGN`, `_pair_transfers`) | `backend/app/services/brim_providers/broker_xtb/plugin.py` |
| Deblock | `backend/app/services/brim_providers/broker_deblock/plugin.py` |
| Revolut (crypto branch) | `backend/app/services/brim_providers/broker_revolut/plugin.py` |
