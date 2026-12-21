---
title: "Allocation tab after the testlist (project 86 and ALLOC): two-level filters, Now and History side by side by measured width, a double press finds the row, a solid class column in the matrix"
category: decision
status: resolved
date: 2026-12-02
tags: [frontend, dashboard, allocation, echarts, layout, responsive, matrix, sticky, release-1.4, project-86]
related:
  - decisions/allocation-filter-by-content-own-endpoint
  - decisions/asset-type-two-level-taxonomy
  - problems/sticky-column-painted-over-by-positioned-cells
  - features/F-054
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: how the Allocation tab lays out and links its charts to its table

## Context

The «Allocazione» tab of project 80 ([[decisions/allocation-filter-by-content-own-endpoint]]) went through the
developer's testlists of 25/11, 01/12 and 04/12/2026. Lane 86 and the ALLOC lots (lane 85's worktree, 04–05/12) turned
the answers into code. This page keeps the choices that are not animation (the tweened figures of the same lane are a
presentation detail, see the CHANGELOG).

## Decisions

### Filters on two levels (D-13, D-14, lot B, `be4075027`)

- A class with its total opens on its asset types, each with its amount and its switch; a class kept in part shows a
  mixed switch, and each panel's title has a switch for everything in it. The request carries `types` beside
  `classes`: a class kept in part lists its kept types in `types` and is not in `classes`. Two fields, not one list of
  types, so that «Stocks on» keeps meaning all the equity, a type bought next month included; `types` serves only the
  classes kept in part. The answer gives each class its types with their amounts, summing to the class.
- **Unclassified** is all on at first, with **No data** and **Other** to switch off; «No data» is the one name of the
  unknown bucket, the Overview's sector included.
- From mixed, one click turns everything on, never off, so a selection is never lost by mistake. The mixed state is
  `aria-checked="mixed"`, hence `role="checkbox"` (the `switch` role does not allow it), and its control sits outside
  the panel's `<summary>` (a switch inside a button is not accessible). Classes are named in the plural; the mixed track
  is filled, with a dash, because the half-tone measured 2.95:1 in light, under the 3:1 a control needs.
- **D-15**: the Class × dimension matrix is built only for Sector and Area (`MATRIX_DIMENSIONS`): a type, or an asset,
  sits in one class only, so a matrix there would say nothing; the backend no longer computes it for Type.
- FILT-R (02/12): the «Remembered for this page» note is gone; «Remove filters» is drawn only with a filter on.

### Now and History side by side, by measured width (SPLIT, `fde9d025b`, `385a7e584`)

- When the results column is at least `SPLIT_MIN_WIDTH = 2 × 328 + 16 = 672` px — two halves as wide as the one chart
  on a phone, plus the gap — «Now» and «History» are drawn side by side and their toggle disappears.
- The decision is a **measure of the column** (`bind:clientWidth`), not a breakpoint: the filters column takes room, so
  a 1280 px screen keeps one chart (625 px of column) while a tablet held upright gets two. The analysis proposed a
  `@container` query at the same 672 px; the code measures instead, because one measure must decide both the layout and
  whether each request asks for the history (`include_history`).
- Accepted cost: with a wide column each opening of the tab asks twice (first without history, then with, because the
  column exists only after the first answer).

### A double press finds the row (ALLOC-3, `20621568f`)

- Double-click or double-tap a country on the map or a slice of the pie: the table opens that bucket's row, scrolls to
  it and flashes it (`AllocationTable.reveal(bucket)`). Hovering a row (mouse only) highlights its country or slice.
- Detected as **two ECharts `click` events on the same item within 400 ms** (`components/charts/doublePress.ts`):
  ECharts sends a `click` for every press whatever the pointer, while a browser's own `dblclick` after two taps is not
  reliable.
- The world map's GeoJSON (about 1 MB) is loaded and registered once per visit by one loader
  (`components/charts/worldMap.ts`), shared by every map.

### A solid class column in the matrix (ALLOC-1, `7ef963b8f`, `f6ebda13e`)

Scrolled sideways, the class column of Class × Area / Sector is a solid strip: the cells pass under it. The cause was a
stacking trap, filed as [[problems/sticky-column-painted-over-by-positioned-cells]].

### Smaller choices (lot C, 01/12)

- The Positions tab's allocation card has the «Analyze» badge and opens the tab on the **Asset** dimension (a prop, not
  persisted).
- The tab's table is a `DataTable` with resize and the eye button, **one `storageKey` for every page**, numbers right
  aligned at fixed widths, long names scrolling, «View Asset» from the shared `assetActions.ts`.
- Each dimension has an icon (`dimensionFace.ts`: Type, Sector, Area, Asset); names hide behind the icons only when
  they do not fit (`ViewModeToggle` `fitLabels`, measured against a hidden copy of the row), and the phone uses the same
  buttons instead of a drop-down.

## Consequences

- The layout depends on a measured width, so its tests set the width; screenshots at fixed breakpoints do not prove it.
- The double-press helper and the map loader are shared chart utilities; the PAC and Rebalancer maps reuse the same
  registered map name.
- The tab caches each answer per session with the report cache's rule (ALLOC-2, lane PERF-A): a write marks it stale,
  never deletes it; a question without the history may be served by the answer with it, never the reverse
  ([[concepts/frontend-session-cache-map]]).

## Links
- [[decisions/allocation-filter-by-content-own-endpoint]] — the tab's design.
- [[decisions/asset-type-two-level-taxonomy]] — classes and types.
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/plan-phase02AllocationUx.prompt.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/analisi-filtro-per-tipo.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/86_allocationUx/notes/analisi-split-icone.md`; lane checkpoints
  `ALLOC-1`, `ALLOC-2`, `ALLOC-3` (coordinator's notes, outside the journal).

## Source files

| Role | Path |
|------|------|
| Side by side (`SPLIT_MIN_WIDTH`, `splitResults`) | `frontend/src/lib/features/allocation/allocationView.ts` |
| Results (charts and table linked) | `frontend/src/lib/features/allocation/AllocationResults.svelte` |
| The table (`reveal`) | `frontend/src/lib/features/allocation/AllocationTable.svelte` |
| The matrix | `frontend/src/lib/features/allocation/AllocationMatrix.svelte` |
| The tab (measures the column) | `frontend/src/lib/features/portfolio-view/PortfolioAllocationTab.svelte` |
| Double press | `frontend/src/lib/components/charts/doublePress.ts` |
| World map loader | `frontend/src/lib/components/charts/worldMap.ts` |
| Answer cache | `frontend/src/lib/features/allocation/allocationCache.ts` |
| Request (`classes`, `types`) | `backend/app/schemas/portfolio/allocation.py` |
| E2E | `frontend/e2e/portfolio/allocation-tab.spec.ts` |
