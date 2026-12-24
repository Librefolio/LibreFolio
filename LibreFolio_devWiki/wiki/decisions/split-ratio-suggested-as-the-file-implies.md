---
title: "Import: a possible split is suggested with the exact ratio the file implies, never a rounded fraction"
category: decision
status: resolved
date: 2026-12-15
tags: [brim, import, split, asset-events, financial-math, release-1.5]
related:
  - decisions/numbers-limited-by-significant-digits
  - concepts/import-todo-signals
  - entities/import-wizard-modal
  - sources/release15-imports-and-transactions
---

# Decision: the split ratio is suggested as the file implies it

## Context

Some brokers write a stock split as «N shares added». The importer raises a `possible_split` signal and offers to
create the SPLIT event, with a ratio computed as (held + added) / held. Until 1.4 the ratio offered was the round
fraction closest to it (3, 3/2, 5/4…, denominator up to 5) whenever one lay within half a percent.

## Options

1. **Keep guessing the round ratio.** Right most of the time; when it is wrong it is wrong without a word.
2. **Show the exact ratio, and say what it is.** Chosen by the developer (15/12/2026).

## Decision

`exact_split_ratio(held, added)` gives the ratio to 15 significant digits, rounded half-even and never snapped. Only
the company knows the ratio it announced, so the field stays editable and a sentence under it says that the ratio
applies to everyone who holds the asset, and that an announced round ratio should be typed in its place.

The guess was dangerous because of where it ends up. A SPLIT event is not a note on the user's own row: it changes the
quantities of every holder of that asset. A visible 1.99987 makes a person stop and type 2; a clean 2 that the app
made up looks already checked.

## Consequences

- The hint and its tolerance are gone; the formula has one home in `financial_math/splits.py`.
- The ratio is one of the figures that tables never shorten.
- If the link between the event and the row is lost later in the bulk editor, the reminder comes back
  (`bcfe28dfb`, 22/12/2026).

## Source files

| Role | Path |
|------|------|
| `exact_split_ratio` | `backend/app/services/financial_math/splits.py` |
| `possible_split_todo` | `backend/app/services/brim_providers/_brim_io.py` |
| Reminder and suggested ratio in the bulk editor | `frontend/src/lib/features/transactions/bulk/bulkTodos.ts` |
| The row that offers the split | `frontend/src/lib/features/transactions/bulk/PossibleSplitRow.svelte` |
