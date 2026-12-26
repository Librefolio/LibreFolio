---
title: "BRIM labels say where the data came from: 🧪 Beta no user, 🔬 Alpha one cooperating user, no label real exports"
category: decision
status: resolved
date: 2026-12-01
tags: [brim, import, docs, labels, beta, alpha, row-skips, release-1.4, lane-82]
related:
  - concepts/brim-unknown-rows-listed-not-guessed
  - decisions/broker-new-export-same-plugin
  - features/F-013
  - sources/release14-broker-imports
---

# Decision: an importer's label says where its data came from

## Context

Until 1.3 «Beta» and «Alpha» on an importer meant roughly «not sure yet». On 01/12/2026, while the new Deblock
importer was being merged, the developer asked for a rule: the label must tell the user **how much real data stands
behind the plugin**, not how the team feels about it. Lane 82 then reviewed every importer (34 plugin folders) against the evidence
(sample README, GitHub issues, the users' material, the journal, the commit that created each plugin), in a read-only
table (`82_enricherAttach/etichette-brim-20261201.md`).

## Decision

The rule (rule 10 of the `brim-plugin` skill, commit `cb6f9ca53`; legend of the user guide's import index and
«Status Levels» of `providers_list.md`):

| Label | Means |
|---|---|
| 🧪 **Beta** | No user behind it: built from samples found online, or from a sender who does not answer |
| 🔬 **Alpha** | A first version to refine, built with a **real user who shares their exports** (masked) and helps check it |
| no label (✅ Stable in the developer list) | Built on real exports from users, covering every scenario they showed, with no doubt left |

How it is applied:

- **Changing a label is a CHANGELOG line**, and touches the card in the import index (four languages), the warning at
  the top of the broker's page and `providers_list.md`.
- **Leaving the beta means adopting `RowSkips`** in the same change (move the plugin from `ROW_SKIPS_PENDING` to
  `ROW_SKIPS_BY_PLUGIN` in `test_brim_row_skips.py`, bump its version): a plugin with a user behind it must list the
  rows it does not know with the issue link ([[concepts/brim-unknown-rows-listed-not-guessed]]).

What moved in 1.4 (lane 82 LABELS, 01/12/2026, and the developer's answers):

- **XTB** 🧪 → 🔬 (the export and ten screenshots of issue #86; `RowSkips` already adopted in lane 83).
- **Intesa Sanpaolo** 🧪 → 🔬, and it adopts `RowSkips` (plugin 1.1.0, `a8726ed38`).
- **Deblock** born 🔬 (the user of #90 transcribed header and types; announced «beta» in the lane, alpha in the
  CHANGELOG).
- **Danske Bank**: the guide had no label, `providers_list.md` said Alpha; now no label anywhere.
- **Revolut** 🧪 → no label; **Trade Republic** stays with none (left beta in lane 73: one real export, ten rows).

The 16 importers of `ff7479a3b` (21/07/2026) and the 9 of `8afec4599` (06/01/2026) were built on synthetic samples (two copied
from Export-To-Ghostfolio, DEGIRO and Trade Republic's Dutch CSV): they stay 🧪 until a user shows up.

## Consequences

- A label is a fact that can be checked: «who sent us a file?» answers it.
- Two calls in the table were judgement, recorded as open by the lane: Revolut (only the Revolut X variant has a
  user; the invest and crypto samples are synthetic) and Trade Republic (ten rows; the Dutch variant never checked).
  The developer chose «no label» for both.
- **Gap (10/12/2026):** Revolut lost the Beta label, but its crypto branch still writes a plain `unsupported crypto
  type` string for unknown types instead of `RowSkips`, against the rule above.
  *2026-12-24: closed in 1.5.*
- **Danske Bank is 🔬 Alpha again** in both the guide and `providers_list.md` (24/12/2026): one real user, still being
  refined, is exactly what the label means.
- **A label now has an effect in the app** (1.5): 🧪 Beta is `is_beta` in the plugin, and the notices of a beta importer
  invite the user to report the row — [[concepts/brim-unknown-rows-listed-not-guessed]].
- The IT/FR/ES cards and broker pages lag behind (translation debt left to the end-of-release translation run).

## Source files

| Role | Path |
|------|------|
| The rule for plugin authors | `.claude/skills/brim-plugin/SKILL.md` |
| Developer list and «Status Levels» | `mkdocs_src/docs/developer/backend/brim/providers_list.md` |
| User guide (legend and cards on the import page) | `mkdocs_src/docs/user/index.en.md` |
| Contract of `RowSkips` adoption | `backend/test_scripts/test_external/test_brim_row_skips.py` |
| Intesa (left the beta) | `backend/app/services/brim_providers/broker_intesa/plugin.py` |
| Journal (not checked) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/82_enricherAttach/etichette-brim-20261201.md` |
