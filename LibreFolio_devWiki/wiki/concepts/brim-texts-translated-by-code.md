---
title: "BRIM texts are translated by code: plugin names and descriptions, notices, evidence captions, refusals"
category: concept
tags: [brim, i18n, frontend, plugins, notices, translations, workstream-s]
related:
  - decisions/import-wizard-default-plugin-check
  - decisions/scalable-two-accounts-two-plugins
  - decisions/plugin-folders-and-split-i18n
  - decisions/i18n-key-rationalization
  - sources/phase00-brim-scalable-2026-10
---

# Concept: BRIM texts are translated by code

## Definition

A BRIM plugin speaks English: its name, its description, its notices, the caption of a notice's evidence rows, its
reason for refusing a file. The frontend shows each in the user's language through a key built from a stable code, and
falls back to the plugin's English text when the key is missing.

## Where It Applies

| Text | Key | Since |
|------|-----|-------|
| Plugin name and description | `brimPlugins.<code>.name`, `brimPlugins.<code>.description` — every plugin, 33 today, brands identical in every language | plan 37, step 12b (`0b5644ab5`, 2026-10-10) |
| Notices | `importWizard.brimNotice.<code>` (`resolveBrimNotice.ts`) | before plan 37; Scalable added twelve codes |
| Evidence captions | `importWizard.brimEvidence.<code>`; an empty caption in the plugin means «use the interface's» | step 12b |
| Refusal reasons | `importWizard.parseRefusal.<code>` (`resolveParseRefusalMessage`) | step 10, with [[decisions/import-wizard-default-plugin-check]]; the Generic CSV's and DEGIRO's codes, five of them shared by any plugin, since release 1.3 (workstream W, lot K2a) |

- `utils/brim/pluginText.ts`, on `translateOr`, serves the plugin select, the report-set card, the About tab and the
  import wizard. Brands get a key too, because svelte-i18n warns in the console for every missing key.
- DEGIRO's rule — notices in the language of the file — gives nothing for Scalable, whose files are always English:
  the interface language wins.
- Guards: `TestPluginTextCatalogues` (every registered plugin has a name and a description in the four catalogues, the
  English identical to the plugin, no orphan code), `TestWhatTheWizardWords` (Scalable's notice and caption keys),
  `utils gate-i18n-usage`.

## What changes next

Backlog C-39 split the catalogues by namespace after 1.2, starting with `brimPlugins`. Workstream U's planned split
goes further: seventeen subsystem catalogues plus a `base`, and each plugin's translations in its own folder —
[[decisions/plugin-folders-and-split-i18n]].

> *2026-11-07 lint:* shipped. `651143e03` and `e47f45c98` (2026-10-12) build the catalogue from its sources: a `base`
> plus one folder per subsystem under `frontend/src/lib/i18n/` (22 today), and each BRIM plugin's `brimPlugins.<code>`
> keys in its own `backend/app/services/brim_providers/<plugin>/i18n/<lang>.json`; `en.json`… are the generated
> catalogue (skill `devpy-i18n`).

## Since 1.4: info notes in four languages, figures written by the wizard

- An info note the user must read (a tax refund as interest, rows not settled, rows of another account, Revolut X's
  near-midnight rows) gets `importWizard.brimNotice.<code>` and `brimEvidence.<code>` in EN/IT/FR/ES whatever the
  file's language (the developer, 11/11/2026, `33fe84540`); the plugin's English stays the fallback. Danske Bank's
  commission notes followed (`c96c354ad`).
- Figures inside a keyed notice are sent as plain numbers in `context`; `resolveBrimNotice.ts` names which params are
  money, price or quantity (`BRIM_FIGURES`) and `utils/currency/messageFigures.ts` writes them like the rest of the
  app, masked under «Hide amounts» (project 66 IMP-AMT). Codes without a key keep the plugin's text —
  [[sources/release14-broker-imports]].

## Since 1.5: tables, suggestions, and a refusal that stays

| Text | Key | Where the code is |
|---|---|---|
| Title of an evidence table | `importWizard.evidenceTitles.<code>` | `BRIMEvidence.title_code` |
| A column the plugin wrote | `importWizard.evidenceColumns.<code>` | `header_codes`, one per column, `''` for a column of the file |
| Comment under a table | `importWizard.brimEvidence.<code>` | `comment_code`, when the notice's own code is not enough |
| Hint on how to split a row | `importWizard.brimSuggestion.<code>` | `split_suggestion_codes` in the todo's context |
| Why an asset has a notice | `assets.modal.importNotices.reasons.<code>` | `BRIMAssetNotice.reason_code` |
| Why a file failed to import | the refusal keys above | `error_code` and `error_context`, kept beside the file |

- **A column of the file is never translated**: the user looks for it in their own file.
- A notice whose sentence needs a value the context lacks shows the plugin's own text, not a template with a hole.
- The refusal used to live only in the answer of the parse. It is now saved with the file (`move_to_failed`), so the
  **Failed** badge of the files list can explain it days later, in the language of whoever reads it.
- Danske Bank's texts are now English in the plugin. They were in Finnish, «the language of the file», which
  left a user of any other language with no text they could read. Crédit Agricole's stay Italian in the plugin, but have
  codes, so the interface translates them.

## Source files

| Role | Path |
|------|------|
| Plugin names and descriptions | `frontend/src/lib/utils/brim/pluginText.ts` |
| Notices and evidence captions | `frontend/src/lib/features/transactions/resolveBrimNotice.ts` |
| Refusals | `frontend/src/lib/features/transactions/import/defaultPluginCheck.ts` |
| The catalogue (base source) | `frontend/src/lib/i18n/base/en.json` |
| A plugin's own translations (example) | `backend/app/services/brim_providers/broker_scalable/i18n/en.json` |
| `TestPluginTextCatalogues` | `backend/test_scripts/test_external/test_brim_providers.py` |
| `TestWhatTheWizardWords` | `backend/test_scripts/test_external/test_brim_scalable.py` |
| Codes on the evidence tables | `backend/app/schemas/brim.py` |
| The saved refusal | `backend/app/services/brim/storage.py`, `frontend/src/lib/features/files/FailedStatusReason.svelte` |
| Notice figures | `frontend/src/lib/features/transactions/resolveBrimNotice.ts`, `frontend/src/lib/utils/currency/messageFigures.ts` |
