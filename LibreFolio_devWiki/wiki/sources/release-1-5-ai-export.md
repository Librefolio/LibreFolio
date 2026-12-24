---
title: "Source: AI Export in release 1.5 — one prompt shape, both cost methods, figures that match the app"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/05_aiExport/plan-phase1.5AiExport.prompt.md
tags: [ai-export, prompts, lots, risk, datasets, release-1.5]
related:
  - decisions/ai-export-lots-fifo-and-lifo-side-by-side
  - decisions/ai-export-prompts-answer-first
  - decisions/ai-export-protection-and-market-regime
  - concepts/ai-export-catalog-granularity-and-composition
  - concepts/ai-export-prompt-trials-with-agents
  - entities/ai-export-snapshot-service
---

# Source: AI Export in release 1.5

## Summary

Two plans. The first split the large modules of the backend components and of the frontend renderer without changing a
prompt. The second finished what 1.4 had left: the last five analyses in the answer-first shape, the lots in both cost
methods, a few figures that did not match the app, and the removal of what nobody read.

## Key takeaways

- **One prompt shape** for the 13 analyses; the old one is gone.
- **Lots in FIFO and LIFO side by side**: the AI asks which method applies.
- **30 internal datasets removed**: kept as «available», read by nobody.
- **The portfolio's bad month and volatility come twice**, on today's holdings and on its real history, and the prompt
  says which one decides.
- **Trials of the prompts**, on invented data and with the expected points written before the launch: the answers kept
  the direction of an exchange rate, dated their sources and gave no price target. What did not hold was the length: about
  700 words asked, up to 1,015 given by the analyses that search the web. Reported as it is; the text was not changed
  for it.

## Wiki pages updated

Created: [[decisions/ai-export-lots-fifo-and-lifo-side-by-side]]. Updated: [[decisions/ai-export-prompts-answer-first]],
[[decisions/ai-export-protection-and-market-regime]], [[decisions/ai-export-versioned-snapshot-boundary]],
[[decisions/ai-export-version-bump-once-per-release]], [[concepts/ai-export-catalog-granularity-and-composition]],
[[entities/ai-export-snapshot-service]].

## Source files

| Role | Path |
|------|------|
| Catalogue counts | `backend/test_scripts/test_services/test_ai_export_dataset_analysis_catalogs.py` |
| Prompt texts | `frontend/src/lib/features/ai-export/templates/sharedInstructions.ts` |
| Plan of the split | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/24_aiExportSplit/plan-phase1.5AiExportSplit.prompt.md` |
| Trials | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/05_aiExport/notes/prove-agy-EX.md` |
