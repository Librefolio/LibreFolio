---
title: "Release 1.5 — the frontend: simplification, charts, tables, asset and FX pages, finishing touches"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/29_frontendSimplify/
tags: [frontend, refactor, charts, tables, svelte, assets, fx, performance, release-1.5]
related: [concepts/page-logic-in-state-factories, concepts/one-echarts-host-and-one-echarts-module, concepts/one-placement-engine-for-floating-panels, decisions/first-load-weight-lazy-parts, decisions/chart-details-box-pinned-on-click, decisions/arrow-replaces-the-sign, decisions/asset-list-filters-in-the-address, problems/route-reuse-kept-the-previous-record, problems/caught-api-error-printed-the-password, problems/failed-sign-out-looked-done]
---

# Source: the frontend of release 1.5

## Summary

Seven journal folders of December 2026: the two plans that followed an analysis of the whole frontend
(`29_frontendSimplify`), the charts (`21_charts`), the shared tables (`22_tableComponents`), the last components on the old
Svelte syntax (`25_svelte5Colors`), the asset and FX pages (`18_assetPages`, `20_fxPages`) and the developer's remarks from
using it (`31_refinements`). The aim was less code to maintain with **no change of look that the developer had not seen**.

## Key Takeaways

- **One implementation per mechanism, then the callers**: the chart host, the placement engine, the debounce, the stored
  values, the compact-number formatter, the «is this click outside» test.
- **Large files were split by state, not by length**, and some were first left whole: the bridge was larger than what it
  moved ([[concepts/page-logic-in-state-factories]]).
- **Moving code found the bugs**: rows saved on another asset ([[problems/route-reuse-kept-the-previous-record]]), a list
  that dropped the wrong pairs after a bulk delete ([[features/F-021]]), calendars that closed on choosing a month
  ([[concepts/one-placement-engine-for-floating-panels]]).
- **Weight**: the first load fell to about a sixth ([[decisions/first-load-weight-lazy-parts]]).
- **The console and the sign-out**: [[problems/caught-api-error-printed-the-password]],
  [[problems/failed-sign-out-looked-done]].
- **Percentages of a chart belong to the backend** wherever the chart waits for its data anyway: base 100, the change from
  the first day and a lot's quantity and cost around an event now arrive computed. The footer that sums the rows a user
  selects stays in the frontend ([[concepts/backend-only-calculations]]).
- **Left out of 1.5 by decision**: SvelteKit 3, native dialogs and popovers in place of ours, a sweep to `toSorted`.
  Decided, not built yet: saving a transaction straight from its form, the reads that still fail in silence, the three
  ECharts parts nobody uses.

## Wiki Pages Updated

Created: [[concepts/page-logic-in-state-factories]], [[concepts/one-echarts-host-and-one-echarts-module]],
[[concepts/one-placement-engine-for-floating-panels]], [[decisions/first-load-weight-lazy-parts]],
[[decisions/chart-details-box-pinned-on-click]], [[decisions/arrow-replaces-the-sign]],
[[decisions/asset-list-filters-in-the-address]], [[problems/route-reuse-kept-the-previous-record]],
[[problems/caught-api-error-printed-the-password]], [[problems/failed-sign-out-looked-done]].

Updated: [[concepts/svelte5-runes]], [[concepts/echarts-chart-gotchas]], [[concepts/dual-view-pattern]],
[[concepts/editbuffer-pattern]], [[concepts/fx-range-helper-pattern]], [[decisions/figures-in-the-interface-language]],
[[decisions/zodios-api-client]], [[problems/utc-today-vs-user-calendar]],
[[problems/modal-layers-escape-and-backdrop]], [[problems/select-list-under-the-sticky-table-header]],
[[problems/spa-logout-cross-user-cache-leak]], [[features/F-021]], [[features/F-022]], [[features/F-032]],
[[features/F-033]], [[features/F-071]]; and, for the paths of two removed files, [[features/F-047]],
[[decisions/asset-identity-quoted-code-leads]], [[problems/testid-grep-false-negative]],
[[sources/phase07-part4-transactions-ui]], [[domains/infrastructure]].

## Source files

| Role | Path |
|------|------|
| Simplification plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/29_frontendSimplify/plan-phase1.5FrontendSimplify.prompt.md` |
| Its closing check | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/29_frontendSimplify/CHIUSURA-FS.md` |
| Cleanup plan and closing check | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/29_frontendSimplify/plan-phase1.5FrontendCleanup.prompt.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/29_frontendSimplify/CHIUSURA-FM.md` |
| Charts | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/21_charts/analisi-K7a.md` |
| Tables | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/22_tableComponents/analisi-K7b.md` |
| Svelte 5 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/25_svelte5Colors/plan-phase1.5Svelte5Colors.prompt.md` |
| Asset pages | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/18_assetPages/plan-phase1.5AssetPages.prompt.md` |
| FX pages | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/20_fxPages/plan-phase1.5FxPages.prompt.md` |
| Refinements | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/31_refinements/analisi-rf1.md` |
