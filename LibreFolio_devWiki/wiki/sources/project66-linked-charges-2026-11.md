---
title: "Project 66 — linked charges, a FEE or TAX tied to its transaction (release 1.4, issue #25)"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/
tags: [transactions, fee, tax, linked-charges, lots, brim, bulk-editor, release-1.4, project-66, issue-25]
related:
  - decisions/linked-charges-child-to-parent
  - decisions/linked-charge-lots-step-zero
  - decisions/linked-charge-import-linking
  - decisions/linked-row-change-asks-in-one-window
  - concepts/bulk-queue-matches-the-grid
  - problems/bulk-reset-left-queued-pair-operations
  - problems/bulk-split-half-type-lost
  - problems/grouped-list-selection-took-only-the-page
  - entities/transaction-batch-pipeline
  - entities/lots-analysis-service
  - entities/fifo-lot-engine
  - domains/transactions
---

# Source: project 66, linked charges

## Summary

The folder `Release_2/Phase_1.4/66_feeLinking/` holds project 66 of release 1.4, the answer to issue #25: a FEE or a
TAX can say which transaction it was paid for. Questions with the developer ran from 12/11/2026 (`domande-FEE.md`,
D1–D12); the plan was approved on 16/11; the lane delivered backend (R0–R6), lots (M1–M3), form, table and bulk
editor (F1–F7, C21–C22e), imports (P0–P4a, INV-1/2), testlist lots (TL-1…TL-19), the confirmation windows (DLG-1…6,
plan of 04/12) and two closing lots (PARENT-PICK, IMP-AMT, 09–10/12). The consultant closed the design on
04/12 (`FEE-CHIUSURA.md`), checking the plan against the code. The link itself is filed in
[[decisions/linked-charges-child-to-parent]] (03/12); this ingest adds the rest.

## Key Takeaways

- **The API surface** (verified on the code, 10/12/2026). `POST /transactions/validate` and `/commit` take `ref`
  (a create's name in the batch, ≤ 36 chars), `parent_ref` and `parent_transaction_id` on creates;
  `parent_transaction_id` (`0` = unlink, absent = unchanged) or `parent_ref` on updates — never both. `GET
  /transactions` returns `parent_transaction_id` and `charges_count` and filters `parent_ids` (the charges of these
  parents) and `without_parent` (charge types, no parent, not a leg of a pair: the pickers' candidates). `GET
  /transactions/types` gives each type `charge_role`. A parent is deleted only with its charges deleted, unlinked or
  relinked in the same batch (`chargesDeleteIncomplete`); a charge can always be deleted alone.
- **One batch stage writes links**: `link_charges` (`services/transactions/charges.py`) runs after
  `resolve_create_links`, so the rules are judged on the batch's final state (updates run before creates, so a link
  could not be written row by row). It then checks deleted parents and rows promoted into pairs. `/validate` resolves
  names like `/commit` and never returns new ids, so refusals name rows by index and `ref`.
- **Lots**: a linked charge goes to its parent's lots before the ladder; a parent after the range leaves it orphan
  — [[decisions/linked-charge-lots-step-zero]].
- **Imports**: one certain parent or none; the asset filled only when missing; reimport never links saved rows —
  [[decisions/linked-charge-import-linking]].
- **Changes to a linked row**: saved rows cannot change broker or asset (D6b); an all-new group moves together
  (P-30); the six principles (01/12); one window that shows the whole group (04/12) —
  [[decisions/linked-row-change-asks-in-one-window]].
- **The bulk editor's invariants** found on the way: [[concepts/bulk-queue-matches-the-grid]], with two defects
  already in 1.3.0 — [[problems/bulk-reset-left-queued-pair-operations]], [[problems/bulk-split-half-type-lost]] —
  and the grouped list's selection — [[problems/grouped-list-selection-took-only-the-page]].
- **R0, a pre-existing hole closed first** (17/11, `9fb24b3a2`): a `link_uuid` group of two rows of the same non-pair type
  (two FEEs, two BUYs, two WITHDRAWALs) was accepted. `_validate_linked_pair` now refuses it with
  `pairTypeNotLinkable`. Two old tests leaned on the hole; one passed without proving anything, because its setup was
  refused silently.
- **A Svelte 5 trap** (FIX-T20, `f7615a041`): a `{#snippet}` written as a direct child of a component becomes a prop of
  that component. `ConfirmModal`'s `confirmButton` snippet inside `<ModalBase>` failed svelte-check («does not exist in
  type Props»); it moved to the top level of the component.
- **A test trap** (same lot): a FEE and a TAX of the same day have no guaranteed id order; an E2E assumed it.
- **Read races in the selection-bar flows** (FIX-2): a counter (`clickSeq`) makes a late read answer nothing, and a
  second «Link» during a commit sends nothing.
- **Superseded along the way** (from the consultant's closure): the copy of a charge stays linked → free copy
  (TL-10); open charges take room on the page → they do not (TL-19); a parent after the range → ladder → orphan
  (M1b); the plugin's charge takes the parent's asset → only when missing; Danske split optional → automatic.

## Not done in 1.4

- P4b (eToro by `Position ID`), P5 (seven beta plugins whose amount changes, including the double count of bitvavo,
  coinbase and schwab), P6 (generic CSV with fee/tax columns or `ref`/`parent_ref` rows): moved to 1.5 by the
  developer on 02/12.
- A suggester that proposes links for charges saved before 1.4 (D11 option B): out of scope; links are made by hand.
- Danske Bank notes in the file's language: need a shared frontend piece that translates plugin notes by key.
- Known limit, kept: the selection bar shows nothing while a click's read is running.

## Wiki Pages Updated

- [[decisions/linked-charge-lots-step-zero]] — new.
- [[decisions/linked-charge-import-linking]] — new.
- [[decisions/linked-row-change-asks-in-one-window]] — new.
- [[concepts/bulk-queue-matches-the-grid]] — new.
- [[problems/bulk-reset-left-queued-pair-operations]] — new.
- [[problems/bulk-split-half-type-lost]] — new.
- [[problems/grouped-list-selection-took-only-the-page]] — new.
- Edits proposed to [[decisions/linked-charges-child-to-parent]],
  [[entities/transaction-batch-pipeline]], [[entities/lots-analysis-service]], [[entities/fifo-lot-engine]],
  [[domains/transactions]].

## Source files

| Role | Path |
|------|------|
| General plan, with «Progresso» | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/plan-phase02FeeLinking.prompt.md` |
| Windows plan (DLG) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/plan-phase02FeeLinkingDialogs.prompt.md` |
| Questions and decisions D1–D12 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/domande-FEE.md` |
| The six principles (01/12) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/proposta-cambi-e-legami-20261201-FEE.md` |
| Windows mock note and decisions (04/12) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/mock/NOTA-finestre-legami-20261203.md` |
| What remains | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/66_feeLinking/RESIDUO-FEE.md` |
| Link rules and batch stage | `backend/app/services/transactions/charges.py` |
| List route and filters | `backend/app/api/v1/transactions.py` |
| `pairTypeNotLinkable` | `backend/app/services/transactions/validation.py` |
| Developer manual | `mkdocs_src/docs/developer/backend/transactions/linked_charges/index.md` |
| Service page, «Linked Charges» | `mkdocs_src/docs/developer/backend/transactions/service/charges.md` |
