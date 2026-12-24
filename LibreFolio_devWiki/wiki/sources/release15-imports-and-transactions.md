---
title: "Release 1.5: broker imports, import wizard, bulk editor and transactions"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/02_importPlugins/plan-phase1.5ImportPlugins.prompt.md
tags: [brim, import, wizard, bulk, transactions, credit-agricole, release-1.5]
related:
  - sources/release14-broker-imports
  - features/F-013
  - features/F-103
  - features/F-048
  - entities/import-wizard-modal
---

# Release 1.5 — imports and transactions

Five plan folders of the release in preparation (1.5, not released on 24/12/2026): the import framework and Crédit
Agricole, the plugin catalogue, the wizard, the bulk editor, the transaction form. What this page says is delivered
was checked in the code.

## What changed, and where it is told

| Subject | Page |
|---|---|
| Crédit Agricole: the years before the account export, a securities export alone, a computed opening | [[decisions/import-computed-opening-balance]], [[decisions/credit-agricole-securities-only-cash-neutral-brim]] |
| Beta importers leave a doubtful row out and ask the user to report it | [[concepts/brim-unknown-rows-listed-not-guessed]] |
| One number reader, one date reader | [[problems/broker-number-with-two-separators-misread]] |
| The split ratio is no longer guessed | [[decisions/split-ratio-suggested-as-the-file-implies]] |
| Charges linked by seven beta importers, eToro and the Generic CSV; a reward can be a parent | [[decisions/linked-charge-import-linking]], [[decisions/linked-charges-child-to-parent]] |
| A fee given back is interest (Avanza) | [[decisions/brim-tax-refund-is-interest]] |
| Titles, columns and comments of the evidence tables translated by code | [[concepts/brim-texts-translated-by-code]] |
| Wizard, bulk editor and form split into state modules | [[concepts/large-modal-split-into-state-modules]] |
| An undo that restored another row | [[problems/import-undo-restored-row-of-previous-merge]] |
| A cost typed as a total refused; another row's average shown | [[problems/cost-basis-from-total-refused-by-float-digits]] |
| A note that could not be emptied | [[problems/emptied-note-and-tags-came-back]] |
| Why an import failed, on the files list | [[entities/import-wizard-modal]], «Release 1.5» |

## Smaller facts worth keeping

- **A plugin's `can_parse` reads only the beginning of the file** (`e7cd144c1`), and spreadsheets are read whatever size
  they declare: some bank files state a used range smaller than their rows (`29584aaf2`).
- **The Generic CSV is also an export format.** «Download my data» writes a broker's transactions in it, so its columns
  now cover tags, cost basis, the asset by ISIN, symbol or name, and the two rows of an exchange or a transfer.
- **The apostrophe before `=`, `+`, `-` or `@`** protects a spreadsheet from a text that looks like a formula. The app's
  exports write it, so the Generic CSV import takes it away.
- **The implied rate of an exchange comes from the parse** (`services/brim/pair_rates.py`), because the preview waits for
  the parse anyway; it follows the typed amounts in the browser only after the user changes one.
- **«FX sync» in the bulk editor failed for recent rows**: it asked for days in the future, and the server refuses them.
- **The linked event of a transaction** disappeared from its field when its date was far from the transaction's, as if
  there were no link. The field now shows a saved link at any distance, and says when the events could not be loaded.
- **Changing the asset of a new row** kept the link to the old asset's event, which the save then refused.

The fields the import and transaction answers lost, and the defects found on the way:
[[sources/release15-contract-fields-and-defects]].

## Source files

| Role | Path |
|------|------|
| Import framework | `backend/app/services/brim/` |
| Plugins | `backend/app/services/brim_providers/` |
| Wizard, bulk editor, form | `frontend/src/lib/features/transactions/` |
| Journal: framework and Crédit Agricole | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/02_importPlugins/plan-phase1.5ImportPlugins.prompt.md` |
| Journal: plugin catalogue | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/17_brimPlugins/plan-phase1.5BrimPlugins.prompt.md` |
| Journal: wizard | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/16_importWizard/plan-phase1.5ImportWizard.prompt.md` |
| Journal: bulk editor | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/15_bulk/plan-phase1.5Bulk-analisi.prompt.md` |
| Journal: transactions | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/19_transactions/plan-phase1.5Transactions.prompt.md` |
