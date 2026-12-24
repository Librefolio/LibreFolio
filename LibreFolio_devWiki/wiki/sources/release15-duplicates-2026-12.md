---
title: "Release 1.5 — the hunt for duplicated calculations and helpers"
category: source
source_type: analysis
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/10_duplicates/
tags: [duplicates, refactor, financial-math, helpers, frontend, backend, dates, i18n, release-1.5]
related:
  - decisions/financial-math-one-home
  - concepts/backend-only-calculations
  - sources/release15-portfolio-backend-2026-12
---

# Source: the hunt for duplicates (release 1.5, folder 10)

## Summary

Two sweeps of the whole code, before and after the big files were split. Each copy was sorted by one question: do the two
behave the same? If so the merge is mechanical; if an approved principle already picks one behaviour, it is applied; only
the rest is a question for the developer (eight in the first sweep).

## What it found

- **A second lot engine in the browser**: the lots' average-cost chart recomputed quantity and unit cost with other rules than
  the backend. The backend now sends the state of each lot after each event.
- **Precision lost on the way to a save**: a form cut an annual rate to four decimals (3.125 % became 3.13 %).
- **Around 30 number parsers and 25 date parsers** in the import plugins, 12 copies of one check in the exchange-rate providers.
- **280 groups of interface texts** equal in all four languages; about 25 worth merging. The others are the same words for
  different things.

## The lesson: a copy is often a defect, not only a repetition

A copy is made from the visible part of the original and loses its **guard**. Four found this way, all fixed: «today» read in
UTC (yesterday's date after midnight), a date range losing a day when the clocks change, a date shown one day early west of
Greenwich, and two checks of a return address without the safety test of the shared helper. So look for the guard first when
two copies differ, and fix it with a red test before merging.

The second sweep found **new copies born in the splits themselves**: a file cut in two takes its small helpers with it. Search
for the shared helper before moving a private one. Some findings are still open and listed in the second document.

## Source files

| Role | Path |
|------|------|
| First sweep | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/10_duplicates/D0-doppioni.md` |
| Second sweep, with the state of the first | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/10_duplicates/D0-bis-doppioni-dopo-split.md` |
| Who does what | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/10_duplicates/D0-bis-SMISTAMENTO.md` |
| The home of the calculations | `backend/app/services/financial_math/` |
| The shared safe path | `frontend/src/lib/utils/internalPath.ts` |
