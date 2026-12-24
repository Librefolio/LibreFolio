---
title: "Dual View Pattern (Card Grid + DataTable)"
category: concept
tags: [frontend, ux, pattern, assets, fx]
related_features: [F-021, F-032]
---

# Concept: Dual View Pattern

## Definition
List pages for Assets and FX pairs offer two interchangeable views: a **card grid** (visual, rich with mini-charts) and a **DataTable** (dense, sortable, multi-column). The selected view is persisted in `localStorage` and survives page navigation.

## Where it applies
- `frontend/src/routes/(app)/assets/+page.svelte` — [[F-032]] Asset List
- `frontend/src/routes/(app)/fx/+page.svelte` — [[F-021]] FX List

## Anatomy
```
[Cards | Table]  ← toggle button persisted in localStorage

Card view:  AssetCard / FxCard with mini-chart, badge, key metrics
Table view: DataTable component with sortable columns, filters
```

## Why two views
- **Cards**: discovery and overview — visual hierarchy, trend at a glance
- **Table**: analysis and bulk operations — sorting by multiple columns, dense information

## Implementation notes
- Toggle state key: `assetsViewMode` / `fxViewMode`, scoped per user by `getUserStorage`/`setUserStorage` in
  `ViewModeToggle.svelte` (values `grid` / `list`). *2026-11-07 lint:* corrected from `librefolio-assets-view` /
  `librefolio-fx-view`, which the code does not contain.
- Both views share the same data store — switching doesn't trigger a re-fetch
- Both tables show the change over the chosen period, absolute and as a percentage (assets since 1.5, like FX before).
  A missing change sorts **last in both directions**: counted as zero it would sit among the rows that did not move
- Table uses the generic `DataTable` component from `frontend/src/lib/components/table/`

## Source
`LibreFolio_developer_journal/librefolio/knowledge_base/00_project_overview.md` — "Dual View" entry

## Source files

| Role | Path |
|------|------|
| Asset card | `frontend/src/lib/features/assets/AssetCard.svelte` |
| Asset table | `frontend/src/lib/features/assets/AssetTable.svelte` |
| FX card | `frontend/src/lib/features/fx/FxCard.svelte` |
| FX table | `frontend/src/lib/features/fx/FxTable.svelte` |
| View mode toggle | `frontend/src/lib/components/ui/ViewModeToggle.svelte` |
