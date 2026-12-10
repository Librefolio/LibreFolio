---
title: "Dashboard › Risk follows the broker filter, at the owner's share, over the brokers of the report on screen (reverses R2/N of 07/10)"
category: decision
status: resolved
date: 2026-11-24
tags: [frontend, dashboard, risk, broker-filter, ownership-share, portfolio-view, release-1.4, project-80]
related:
  - features/F-111
  - features/F-054
  - decisions/broker-page-is-a-portfolio-view
  - problems/portfolio-cache-ignored-role-and-share
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: the Dashboard's Risk tab follows the broker filter

## Context

On 07/10/2026 (page cache, phase 1, item R2/N) the developer chose «only the owned brokers, like the rest of the
Dashboard» for the risk scope: the Risk tab asked over **every** broker the user owns, whatever the broker filter, and a
subtitle (`risk.dashboardFullPortfolio`) said it read the whole portfolio. An E2E (`dashboard-cache.spec.ts`) pinned it.

On 24/11/2026 the developer reported it as an oversight: «i filtri se ci sono vanno rispettati». Every other Dashboard
tab (Overview, Positions, Allocation, Transactions) and the AI Export from the Dashboard already received
`activeBrokerIds`. The worker's analysis showed it was not an oversight but a written choice, in four places (the
header of `PortfolioRiskTab.svelte`, the subtitle key in four languages, the user guide, the E2E): the decision is
reversed, not patched.

## Options Considered

1. **Follow the filter** (`activeBrokerIds`) as soon as it changes.
2. **Follow the brokers of the report on screen** (`appliedBrokerIds`), which change only when the filtered report has
   arrived.

## Decision

Option 2 (lane 80B, RSK-F, `f2007f662`). A filter reaches the report after a 2-second debounce and after the load; until
then the `summary` on screen — the net worth the panel uses as `scopeValue`, and the positions — still belongs to the
old scope. A panel following the filter would put the money of one scope beside the percentages of another. This is the
same pattern as `targetCurrency={appliedCurrency}`, which the tab already used.

- `PortfolioDataState.appliedBrokerIds` is written **by whoever writes the `summary`**: `applyReport(report, scope)`
  and the live price poll (every 60 s), which can write the summary of a newer filter than the one applied if the
  filtered report takes more than about a minute. The reviewer found that case; a test was red first.
- **The share stays the owner's.** The broker counted whole (`apply_ownership_share: false`) belongs to the broker's own
  page only ([[decisions/broker-page-is-a-portfolio-view]]); the filtered Dashboard counts the user's share, as its
  report does.
- With a subset, the panel prints `risk.internalSubset`, the broker page's label; the old subtitle key is removed.
- `broker_ids` is never sent empty: an empty set falls back to the owned brokers, and before the first report the scope
  is `activeBrokerIds`. An absent `broker_ids` would let the backend widen the scope to every broker the user can see,
  viewer and editor ones included.
- Frontend only: `RiskScope.broker_ids` already existed; no API change.

## Consequences

- The E2E is inverted: with a filter on one broker, every risk question, «Aggiorna» included, is over that broker alone
  and never at the whole share (`filteredScopeViolations`).
- Every Dashboard tab now answers one scope; the panel says when it reads a subset.

## Links
- [[features/F-111]] — the Risk tab; [[features/F-054]] — the Dashboard.
- [[decisions/broker-page-is-a-portfolio-view]] — the whole-broker amounts of the broker page.
- Commits: `f2007f662` (fix), `22b55bf72` (docs); merged with `7f723f6a8`.
- Source: the lane checkpoint `80B-RSK-F-CHECKPOINT.md` (coordinator's notes, outside the journal).

## Source files

| Role | Path |
|------|------|
| The tab's scope from the applied brokers | `frontend/src/lib/features/portfolio-view/PortfolioRiskTab.svelte` |
| `appliedBrokerIds`, written with the summary | `frontend/src/lib/features/portfolio-view/portfolioData.ts` |
| Passes the applied brokers | `frontend/src/lib/features/portfolio-view/PortfolioView.svelte` |
| Levels panel (`scopeValue`) | `frontend/src/lib/features/risk/levels/RiskLevelsPanel.svelte` |
| Whole-broker scope of the broker page | `frontend/src/lib/features/risk/riskWholeBroker.test.ts` |
| E2E of the scope | `frontend/e2e/portfolio/dashboard-cache.spec.ts` |
