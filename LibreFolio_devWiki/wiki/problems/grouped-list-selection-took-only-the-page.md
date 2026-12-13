---
title: "Grouped transaction list: the selection bar counted every page, its actions took one"
category: problem
status: resolved
date: 2026-12-02
tags: [frontend, data-table, selection, pagination, transactions, linked-charges]
related: [concepts/bulk-queue-matches-the-grid, sources/project66-linked-charges-2026-11]
---

# Problem: the counter and the actions read different row sets

## Symptom

In the Transactions list grouped by parent (linked charges folded under their parent), select rows on two pages: the
selection bar said «3 selected», «Copy» copied 3, but «Delete» and the other bar actions received only the rows of
the page in view. Noticed by lane 85 (button standard) on 02/12/2026 and fixed by project 66 (BULK-SEL).

## Root cause

Grouping made `TransactionsTable` paginate by itself: it passes `DataTable` only the page in view (`data`) and every
row in `fullData`. The counter and «Copy» read `fullData`; the bar actions received `selectedRows`, which looked the
selected ids up in `selectionData ?? data` — the page. The flat list was not affected, because there `data` is
already every row.

## Solution

`DataTable.svelte`: `selectedRows` reads `fullData ?? selectionData ?? data`, in the order of the source (before: the
order of the clicks). The bar actions, their count and the footer sums read the same rows the counter counts. The bulk
editor (`selectionData` without `fullData`) is unchanged. An existing test that pinned the old behaviour was rewritten.
Commit `ea9863393`, Fixed line in the CHANGELOG.

## Prevention

A count shown to the user and the action that acts on it must read **one** derived set. When a parent component
paginates for the table, the table's own selection must still look at the full source.

## Related change: the page counts parents only

Lot TL-19 (developer's choice (b), 02/12/2026): in the grouped list a page of N rows holds N parents or free rows;
open charges are added under their parent without taking room (`countsOnPage` in `txTableRows.ts`,
`paginateFlat(…, 'openers')` in `dataTableLogic.ts`), and the item count counts the same rows. Opening a parent's
charges never pushes a transaction to the next page. The bulk editor's grid keeps the default fill (`'rows'`). It
reversed F5 (19/11), where open charges took room on the page. Commit `af85d1827`.

## Source files

| Role | Path |
|------|------|
| `selectedRows` | `frontend/src/lib/components/table/DataTable.svelte` |
| Grouped pagination | `frontend/src/lib/features/transactions/txTableRows.ts` |
| `paginateFlat` fill | `frontend/src/lib/components/table/dataTableLogic.ts` |
| The list | `frontend/src/lib/features/transactions/TransactionsTable.svelte` |
