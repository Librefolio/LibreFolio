---
title: "Dashboard «Global» positions: the sum of the brokers, never one broker recomputed"
category: decision
status: resolved
date: 2026-11-16
tags: [dashboard, positions, aggregation, financial-math, yield-on-cost, api, issue-80, project-74, release-1.4]
related:
  - concepts/holdings-performance-panel
  - concepts/portfolio-report-unified
  - decisions/yield-on-cost-definition
  - decisions/broker-page-is-a-portfolio-view
  - decisions/financial-math-one-home
  - decisions/one-colour-rank-per-asset
  - decisions/lots-fifo-and-lifo-one-request
  - sources/release14-rewards-lifo-global-view-2026-11
---

# Decision: an asset held at several brokers is one row by summing the brokers

## Context

Issue #80 (Daneltones8): in Dashboard › Your Positions the Portfolio and Period views showed the same asset on one row
per broker, and the return chart drew one line per asset × broker in the same colour, solid and dashed, overlapping.
The lots analysis already worked across brokers. Project 74 (16/11/2026, merged `8cbd11310`) added a «Global /
Broker» selector to the panel.

## Decision

**P3 (developer): the group is the sum of its brokers, never a recomputation as if they were one broker.** Each
broker keeps its own cost, lots and sales; amounts are summed and every ratio is derived **from the sums**, never
averaged. Every formula lives in `financial_math/portfolio/asset_groups.py` (`03ebfe565`) and reuses the layer's one
formula for each ratio ([[decisions/financial-math-one-home]]). **A sum with an unknown part is unknown** («—»): a
partial sum would understate in silence.

Why not one replay over all brokers: a sale keeps the cost **of the broker that sold**. Buy 10 at 100 on A and 10 at
200 on B, sell 5 on B at 250: the realized gain is B's, 5 × (250 − 200) = **+250**. A single FIFO over the two would
take A's lot and say +750, a gain that never happened. And averaging ratios is wrong the other way: A +10 % on 1 000
and B −10 % on 9 000 is (100 − 900) ÷ 10 000 = **−8 %**, not the 0 % of the average. Both examples are pinned in
`test_asset_groups.py`.

### Column by column

| Figure | Global rule |
|---|---|
| Quantity, value, unrealized P&L, day change; the Period's P&L, start and end values, realized, income, fees | Σ of the brokers |
| P&L % | Σ P&L ÷ Σ cost (`returns.gain_loss_ratio`) |
| Day change % | Σ change ÷ Σ value the day before (`returns.change_ratio`) |
| Price | the asset's when the brokers agree, otherwise unknown; the valuation source is the least reliable member's |
| Average price | Σ(price × quantity) ÷ Σ quantity: total cost over total quantity, in the rows' own unit (works with a quote base of 100) |
| Annualized (Portfolio) | `net_holding_return` on the sums, from the first transaction of the first broker |
| Yield on Cost (Q1) | Σ(income per eligible unit × quantity) ÷ Σ(average price × quantity): each broker's YOC weighted by its cost; any broker unavailable → the group unavailable; no income anywhere → «no income» |
| Period % | Σ P&L ÷ Σ bases, each the start value plus what entered in the period (`contributions.base_entries`, `period_base`); a move between members counts nothing |
| Annualized (Period, open) | on the same base, from the oldest open lot (`contributions.annualization_window`) |
| Closed | only when **every** broker is at zero; the same base, over the days from the first opening to the last close; over the whole period when units left a member in a way its result does not cover (`contributions.exits_covered`: moved outside the scope, still in transit at the end, of unknown value, or a short bought back with units from outside the scope), and no annualized return if no member held the asset at the start |
| Other period effects (Q2) | summed by kind, with the brokers' icons («because Global is global») |

An internal transfer between two members splits its result between their rows and cancels in the sum. **Invariant,
tested**: a Global row's P&L equals the sum of its Broker rows and the last point of the existing `(asset, broker_id
null)` series of `POST /portfolio/positions-series`, which already summed over brokers; the series endpoint did not
change.

### The YOC choice

[[decisions/yield-on-cost-definition]] had rejected «one asset-wide value across brokers», because it mixes different
costs and histories. Global does not reopen it: it takes each broker's own YOC and weights it by that broker's cost
(developer, Q1, 16/11/2026). The per-broker definition stays for the Broker view.

### API and frontend

- `POST /portfolio/report` takes `group_by: "broker" | "asset"` (default `broker`, unchanged); `metadata.group_by`
  repeats it. Only `summary.holdings`, `summary.holding_groups` (by type, `broker_id` null),
  `positions_contribution.positions` and `.other_effects` change; every row carries `broker_ids`. An addition, not a
  breaking change.
- `group_by` is part of the **report's cache key** (`report.py`) but not of the engine run: Global is a view of the
  same engine run, and costs only the building of the rows.
- The Dashboard's main report always stays in Broker mode: KPIs, allocations, history, risk, the broker page and the
  PAC read `summary.holdings` per broker. In Global, the panel's own contribution request — the light report the
  Period view already asked separately (`contributionCall`) — is sent with `group_by=asset`, and its `summary` gives
  the grouped holdings (`groupedSummary` in `portfolioData.ts`). The live price poll, after refreshing the main
  summary, asks a grouped light summary too (`lightSummaryCall(scope, 'asset')`), so the Global rows follow the prices.
  Switching mode asks nothing when the other grouping's answer is cached (`groupingChanged()`).

```mermaid
flowchart LR
  T[Global / Broker selector] --> M[main report<br/>always Broker]
  T -->|Global| C["contribution report<br/>group_by=asset"]
  C --> E[same engine run<br/>engine key unchanged]
  E --> F[facts per asset × broker]
  F --> G["asset_groups.py<br/>sums, ratios of sums"]
  G --> R[rows: holdings, holding_groups,<br/>contribution, other effects]
  T -->|Global| S["positions-series<br/>broker_id null (existed)"]
```
- The selector shows only with **two brokers or more** in scope, never on a broker page. The choice is stored per
  device in localStorage (`dashboard-positions-grouping`) and read **synchronously** before the first request; a read
  inside `$effect` would fire a Broker request first and then the Global one. `ViewModeToggle` became generic
  (`options`, `compact`, optional `storageKey`); the Broker column shows the brokers' icons (`BrokerBadgeStack`).
- Changing mode maps the chart's ticked rows: Broker → Global ticks their assets, Global → Broker ticks all their
  broker rows.

## The trap found in the final review

At first a Global row of an asset held at **one** broker kept its `broker_id`. So the same asset could get different
keys in the two views — an asset moved from A to B was `asset-B` in Portfolio and `asset-0` in Period — and the chart
selection broke. Now **every** Global row has `broker_id` null and its brokers in `broker_ids`, even with one broker;
the tables draw the single broker's badge from `broker_ids`. Rule: in a grouped view the row key must not depend on
how many members the group has.

## Source files

| Role | Path |
|------|------|
| Group math | `backend/app/services/financial_math/portfolio/asset_groups.py` |
| Portfolio rows | `backend/app/services/portfolio/summary.py` |
| Period rows and other effects | `backend/app/services/portfolio/positions.py` |
| Query and cache key | `backend/app/schemas/portfolio/report.py`, `backend/app/services/portfolio/report.py` |
| Panel and selector | `frontend/src/lib/features/dashboard/PositionsPanel.svelte`, `frontend/src/lib/components/ui/ViewModeToggle.svelte`, `frontend/src/lib/components/ui/display/BrokerBadgeStack.svelte` |
| Frontend data | `frontend/src/lib/features/portfolio-view/portfolioDataScope.ts` |
| Tests | `backend/test_scripts/test_services/test_financial_math/test_asset_groups.py`, `backend/test_scripts/test_api/test_portfolio_group_by_api.py`, `frontend/e2e/portfolio/dashboard-grouping.spec.ts` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/74_dashboardAggregate/plan-phase02DashboardAggregate.prompt.md` |
