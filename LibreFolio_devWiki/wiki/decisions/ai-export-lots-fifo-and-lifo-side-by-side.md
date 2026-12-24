---
title: "AI Export prints every lot table once, with FIFO and LIFO side by side"
category: decision
status: resolved
date: 2026-12-16
tags: [ai-export, lots, fifo, lifo, taxes, prompts, versioning, release-1.5]
related:
  - decisions/ai-export-prompts-answer-first
  - decisions/lots-at-the-owners-share
  - decisions/ai-export-version-bump-once-per-release
  - entities/lots-analysis-service
  - entities/ai-export-snapshot-service
  - sources/release-1-5-ai-export
---

# Decision: the export gives both cost methods, and the AI asks which one applies

## Context

Release 1.4 added LIFO beside FIFO in the lots page. The AI Export still carried FIFO only, so an answer on taxes for a
user whose country uses another method started from the wrong gains. The method, like the tax regime, is a fact about
the person that LibreFolio does not store.

## Options

- **A preference of the user**, FIFO or LIFO, that the export follows. It does not cover a user with two brokers taxed in
  different ways, and a view chosen for a panel is not a tax fact.
- **The method from the broker's tax regime**. A broker whose regime nobody filled in counts as one precise regime, so
  figures already shown would change for people who never chose, those of other countries included.
- **Both methods, always** (chosen by the developer, 15/12/2026): nothing to store, and the AI asks for the regime when
  the conversation does not say it.

## Decision

- **One row per lot**, identified by the transaction that opened it, which is the same in both methods. What does not
  depend on the method (opening date, original quantity and cost, broker…) is written once; the rest is a pair,
  `{"fifo": …, "lifo": …}`, printed as two adjacent columns. Where the two are equal the renderer writes `=`.
- **The method is not in the request, nor guessed in the data.** The prompt asks for the country, the regime and the
  method. Until the user answers, both figures are given where they differ, never one alone.
- Different sets of lots between the two methods are an **error** (`LOT_SET_MISMATCH`), never a table with holes. A lot
  closed before the period is dropped only when it is closed in both.

## Consequences

- The prompts with lots grew by 6–7 % only.
- In the same release three figures were made to agree with the app:
  - a **unit price** is written as quoted, with the quantity it is quoted for (a bond at 98.70 per 100), no longer
    brought back to one unit;
  - the **income** total is the Dashboard's, amounts that cannot be converted are listed, and the total is null when
    nothing converts and 0 when there was no income;
  - the **cost** of a position is the engine's, not average cost × quantity.

## Source files

| Role | Path |
|------|------|
| The pair and the match of the two methods | `backend/app/services/ai_export/components/payloads/lot_methods.py` |
| Lot tables | `backend/app/services/ai_export/components/portfolio_financial.py`, `backend/app/services/ai_export/components/asset_core.py` |
| Two adjacent columns, the `=` sign | `frontend/src/lib/features/ai-export/templates/snapshot/methodPairs.ts` |
| Component versions | `frontend/src/lib/features/ai-export/templates/snapshot/componentVersions.ts` |
| Rules of reasoning on the method | `frontend/src/lib/features/ai-export/templates/sharedInstructions.ts` |
