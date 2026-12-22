---
title: "Figures that move to their new value: start at the value, keyed to their row, bounded, still under reduced motion"
category: concept
status: active
date: 2026-12-02
tags: [frontend, animation, svelte5, datatable, dashboard, allocation, accessibility, reduced-motion, release-1.4, project-86]
related: [concepts/stale-while-revalidate-page-cache, concepts/page-busy-refresh-button, decisions/bulk-and-row-actions-hidden-or-off-with-reason, decisions/allocation-filter-by-content-own-endpoint, sources/project85-77-ui-standards-2026-12]
---

# Concept: figures that move instead of jumping

## The request

The developer (01/12/2026): after a refresh **no figure may jump**; every one rises or falls to its new value. The
Dashboard already kept its summary on screen during a refresh (`summaryLoading = reportLoading && !summary`), and a
mounted `TweenedValue` always animates — so the figures that jumped were exactly those printed as text:
percentages in brackets, the net deposited capital, the cash balances, the «no shares» amounts, and every cell of a
`DataTable` (86 ANIM analysis).

## The pieces

| Piece | Where | What it does |
|---|---|---|
| `TweenedValue` | `components/ui/TweenedValue.svelte` | a number tweened from old to new (900 ms); counts up from 0 on first mount unless a parent called `setTweenHydration(() => true)` |
| `CurrencyAmount tweened` | `components/ui/display/CurrencyAmount.svelte` | only the **number** tweens (`formatCurrencyAmountNumber`); the currency stays HTML (`formatCurrencyCodeHtml`), so `.emoji-flag` and the rules that hide a repeated flag or code still apply |
| `TweenedCell` | `components/table/TweenedCell.svelte` | a `custom` cell of `DataTable`: starts at its value, moves 0.7 s to a new value of the **same** figure, jumps on a new `jumpKey` (another currency) |
| `prefersReducedMotion()` | `utils/reducedMotion.ts` | read at each use, never cached; `false` where there is no `matchMedia` (server, jsdom) |

## The rules worth remembering

1. **Never count up from zero a figure the page already knows.** A table drawn, sorted or paged starts at its value;
   a tab that already had an answer (`PortfolioAllocationTab` sets `setTweenHydration(() => true)`) shows it at once
   and moves only on later changes.
2. **A figure travels only from its own old value.** `DataTable` rendered rows `{#each paginatedData as row}`
   **without a key**, so after a sort or a filter a cell received another row's value and would have animated from
   it. The chosen path (a) keys the rows (`uniqueRowKeys` over `getRowId`, duplicates ranked) and the cells by column;
   Svelte moves the `<tr>` with its components. Path (b), a per-table map `rowId → last value`, was rejected as more
   code with its own behaviour. The key also fixed the other stateful cells (editable inputs, marquees).
3. **Bounded.** `DataTable` allows motion only with **at most 50 rows in view** (`setTableMotion`,
   `TABLE_MOTION_MAX_ROWS`, about 400 animations at once; developer, 01/12/2026). Beyond, the cells jump; the same table
   moves at 25 per page and jumps with «All» on 300 rows — on purpose. Crossing the threshold mid-animation reaches the
   new value at once (`duration: 0`), which is the old jump, never a wrong value.
4. **Reduced motion.** With `prefers-reduced-motion: reduce` every tweened figure jumps (78 TL-D, `8e41ab05d`): the
   duration becomes 0, which Svelte's `tweened` applies at once.
5. **A new format is drawn at once** (the privacy toggle, the language): no movement for a change that is not a value.
6. **Keep the grid still**: `tabular-nums` on the moving figures (86 ANIM 1c), so the digits do not shake the layout.
7. **A copy never takes a frame.** «Copy cell» and «Copy row» read the screen, so while a figure moves `TweenedCell`
   writes the figure it is moving to in `data-copy-text`, masked where the formatter masks (release 1.5, COPY-TW).
   The last frames already read like the arrival figure: a test waits for the attribute to go, not for the text.

## Traps met

- **A `matchMedia` mock that answers yes to everything** also says yes to `prefers-reduced-motion`: the figures stop
  moving and a «red» test of the animation is false (86 ANIM 1b, `AllocationResults` and the Allocation tab). A mock of
  `matchMedia` in an animation test must answer `false` to the reduced-motion query.
- The first version of the cash balances tweened a plain-text amount and lost `.emoji-flag`, which the flag-font E2E
  looks for: tween the number, keep the currency markup.
- The balances' `{#each}` had no key and was sorted by amount: a reorder moved a chip to another currency. Keyed by
  currency code.

## Where it is used (b807ad21c)

Dashboard summary cards (brackets, net deposited via `KpiDivergingFlowBar numericValue`, cash balances, allocation
list), the Allocation tab's base tiles, pie centre and map caption, the Exposure / Contribution / Other effects tables
and the allocation table and matrix (`TweenedCell`), and since 22/12/2026 the risk/return figures too (`TweenedCell`
with `jumpKey` = row and column, its `data-measured` passed through `attributes`; the risk feature's own cell is gone).
Charts animate through ECharts on their own.

## Source files

| Role | Path |
|------|------|
| Tweened number | `frontend/src/lib/components/ui/TweenedValue.svelte` |
| Amount with currency | `frontend/src/lib/components/ui/display/CurrencyAmount.svelte` |
| Table cell and motion bound | `frontend/src/lib/components/table/TweenedCell.svelte` |
| Row keys | `frontend/src/lib/components/table/dataTableLogic.ts`, `frontend/src/lib/components/table/DataTable.svelte` |
| Reduced motion | `frontend/src/lib/utils/reducedMotion.ts` |
| Risk table's use | `frontend/src/lib/features/risk/RiskReturnLevel.svelte` |
| What a copy reads | `frontend/src/lib/components/table/rowCopyText.ts` |
| Tests | `frontend/src/lib/components/table/TweenedCell.test.ts`, `frontend/src/lib/components/table/DataTable.tween.test.ts` |

Journal: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/notes/anim-analisi.md`.
