---
title: "Risk columns of the asset list: each row sends its own asset's Risk-tab requests (`asset` scope), never one `asset_set` request"
category: decision
status: resolved
date: 2026-11-19
tags: [frontend, risk, assets, asset-list, datatable, performance, release-1.4, project-70]
related:
  - features/F-112
  - features/F-113
  - concepts/risk-binding-decisions
  - decisions/risk-free-rate-one-per-reader
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: one request per row for the asset list's risk columns

## Context

D54, one of the risk decisions of 09–10/2026 ([[concepts/risk-binding-decisions]]), promised risk columns in the asset list, hidden by default; they were never built (item B2 of
[[features/F-112]]). Project 70 took them as RN-23 (developer, Q10 a): the page's period and currency, the max drawdown
shown, the other measures in the column menu, the same «—» with a reason as the lab's table. The plan added one rule:
**each row is measured on its own asset and its own window**, so it shows the same number as that asset's Risk tab with
the same settings.

The obvious request does not satisfy that rule. An `asset_set` request measures every asset on **one shared calendar**
(each series is carried onto the other assets' quote days; `asset_set_kpi` says «on one shared calendar»). With a block
of 100 assets in one request, a row's figure would depend on its neighbours.

## Options Considered

1. **One `asset_set` request for the page.** Cheapest in requests, wrong by the rule above.
2. **A new backend mode, «one window per asset», batched.** Measured before choosing: the price read is about a third
   of a row's request, so a batching mode would save little.
3. **Each row sends the Risk tab's own requests on that one asset** (`asset` scope), cut to the analytics the columns
   read, a few at a time.

## Decision

Option 3, no backend change (`d32c065b8`, `frontend/src/lib/features/risk/assetListRisk.ts`):

- **Historical wave**: `historical_kpi` (worst and best day) and `drawdown_summary` (max drawdown, largest rally), as L1
  and «How does it move?» read them. **Current-composition wave**: `historical_kpi` (Sharpe, Sortino) and
  `asset_risk_return` (volatility, annual return), as L3's own row reads them. Same period, currency and rate → the
  same numbers as the tab.
- Requests go through `queryRisk` (its cache, its in-flight sharing, its staleness after a sync), four at a time, and
  only in the table view.
- Eight columns (`ASSET_LIST_RISK_COLUMNS`): max drawdown visible; volatility, annual return, Sharpe, Sortino, worst day,
  best day, largest rally in the column menu. A null figure carries the engine's error code, so the cell says «—» with
  its reason and the row sorts last, never as a zero; «…» while waiting.
- An answer for a superseded question (another period, currency or rate: `assetListRiskKey`) is discarded; the page
  publishes `data-risk-columns` (idle / loading / ready) and adds it to `data-busy`.

## Consequences

- The Asset Detail tab opens in the asset's currency, the list in the page's currency: the same figure appears only
  with the same settings, not with the two pages' defaults.
- The columns follow the reader's risk-free rate, which is part of their question
  ([[decisions/risk-free-rate-one-per-reader]]).
- **Trap met on the way**: the first E2E showed every row as «execution_failed» — the current-composition request lacked
  `composition_policy = current_buy_and_hold`; the backend answered 422 and the Zod schema does not check that field. A
  failed wave now empties only its own columns (`Promise.allSettled`), and the E2E asserts that every column response is
  200 and compares a figure with the tab's whole historical wave.
- Sync and Refresh of a row, and the sync dialog, re-ask the figures (`invalidateAssetPrices`).

## Links
- [[features/F-112]] (B2), [[features/F-113]] (the Asset Detail tab the figures match).
- [[concepts/risk-binding-decisions]] — D54.
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/plan-phase02RiskNext.prompt.md` (RN-23).

## Source files

| Role | Path |
|------|------|
| Requests and figures per row | `frontend/src/lib/features/risk/assetListRisk.ts` |
| The columns | `frontend/src/lib/features/assets/AssetTable.svelte` |
| The page (table view, busy state, re-ask) | `frontend/src/routes/(app)/assets/+page.svelte` |
| E2E | `frontend/e2e/assets/asset-list.spec.ts` |
