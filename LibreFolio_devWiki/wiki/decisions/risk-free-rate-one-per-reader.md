---
title: "The reader's risk-free rate: one fixed rate for every risk page and the three rate signals, kept in the browser, sent with each request"
category: decision
status: resolved
date: 2026-11-18
tags: [frontend, risk, signals, sharpe, sortino, omega, risk-free-rate, browser-storage, release-1.4, project-70]
related:
  - features/F-111
  - features/F-112
  - features/F-113
  - concepts/risk-binding-decisions
  - domains/signals
  - problems/store-getter-writes-state-in-derived
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: one risk-free rate per reader, shared by every risk page and the rate signals

## Context

Until 1.3 the Dashboard and broker risk tabs always measured Sharpe against 0 % and the Sortino above a 0 % threshold:
`appliedRiskFreePercent` in `RiskLevelsPanel.svelte` was declared at 0 and never set (items **C4** and **C5** of
[[features/F-111]]). The Asset Detail risk tab had a rate field of its own, and the chart signal Rolling Sharpe its own
parameter `risk_free_annual_rate`. In the engine the rate was already a parameter starting at 0: `risk_free_annual_rate`
in five analytics, `target_annual_return` for the Sortino.

Project 70 asked the developer two questions (`domande-RISK.md`, answered 16/11/2026).

## Options Considered

- **Q9, the rate and the Sortino threshold:**
  - **a)** keep 0 everywhere and say so on the theory page (the lane's proposal, with b for later);
  - **b)** one setting of the user, used by every surface.
- **Q9 bis, the form of the rate:**
  - **a) a number**, a fixed annual rate the user types, the same for the whole period: simple, and every analytic
    already reads it;
  - **b) an asset** to choose (for example a money-market ETF on €STR), its daily return being the «risk-free» one: more
    precise when rates move, but it needs quotes, coverage and a warning when the asset has no history.
- **Which measures read it**: one value for Sharpe's rate and the threshold of Sortino, semi-deviation and Omega, so every
  «excess» measure speaks of the same threshold.

## Decision

The developer, 16/11/2026: **Q9 b** («andrebbe data la possibilità all'utente di metterlo»), **Q9 bis a** («tanto vale
per i calcoli mettere un numero fisso … il campo editabile e comune a tutti quelli che lo usano»), one value for every
measure. The hint beside the field suggests a short government bill (the 12-month bill or a 2-year bond in Italian), not
a 10-year bond, whose yield also pays for duration and country risk. Built 18–19/11/2026:

- **One value, in the browser.** `riskFreeRateStore.svelte.ts` keeps the rate in percent under a per-user key
  (`lf_<userId>_risk_free_rate_percent`), like the shared benchmark (`riskBenchmarkStore`); it starts at 0 %, is re-read
  when the account changes and reset with the session. The backend stores nothing: the rate travels with each request.
  A value the engine would refuse is not taken (`parseRiskFreePercent`).
- **One rate, two parameters.** `riskFreeParameters()` (`riskFreeRate.ts`) sends the same number as
  `risk_free_annual_rate` and `target_annual_return` to every analytic that declares them, so Sharpe's rate and the
  threshold of Sortino, Omega and the semi-deviation never differ.
- **A figure names the rate its answer used**, never the field's current value: `usedRiskFreeRate()` reads
  `metadata.risk_free.annual_rate` from the response. With 0 the old texts stay; with a rate, sibling keys `…WithRate`
  (`withRateKey`).
- **The signals are bound, not configured.** Rolling Sharpe, Rolling Semi-deviation and Rolling Omega declare their rate
  parameter with `x-control: "risk_free_rate"`; the chart's settings show no second field, and `requestBuilder` fills
  it from the store. The value a signal had saved before is no longer read (no migration). The three signals are
  `compatible_domains = (ASSET,)`, so no FX chart reads the rate.
- **A change re-asks what reads it.** `readsRiskFreeRate(configs, definitions)` tells whether a chart's signals read
  the rate; the Asset Detail page re-requests its chart when the reader changes the rate in its Risk tab («A»), and the
  asset list re-requests only the cards whose saved signals read it («A2»). The response cache is keyed on the request
  body, which changes with the rate. The asset list's risk columns follow it by construction
  ([[decisions/asset-list-risk-columns-one-request-per-asset]]).
- **Where the field sits.** RN-21 put it under the period line (`RiskPeriodLine`), because the rate also changes
  «How does it move?», which sits above L3. Since 24/11/2026 (project 81, U25) it sits beside «Compared with» in L3's
  benchmark block on the Dashboard, the broker page and the lab (`L3Benchmark.svelte`, `AssetSetRiskPanel.svelte`); on
  one asset, where that block is gone, it stays in the panel header (`RiskPanelHeader`, `riskFreeRate={oneAsset}`).

## Consequences

- C4 and C5 are closed: the Dashboard and broker pages measure Sharpe and Sortino above the reader's rate.
- A new rate keeps the answers on screen until the new ones arrive (D-24, project 78 TL-D, `9d2b93448`): the
  benchmark's row, beta and correlation stay, and the rate-dependent figures move when their answer lands.
- The correlation and the replay do not read the rate and are not re-asked.
- The first store wrote a `$state` inside its getter and broke readers inside `$derived`
  ([[problems/store-getter-writes-state-in-derived]]).
- The theory page of the Sharpe ratio explains why a short-term rate (RN-24); Omega has its own page.

## Links
- [[features/F-111]], [[features/F-112]], [[features/F-113]] — the three risk surfaces that read the rate.
- [[domains/signals]] — the rolling risk signals.
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/plan-phase02RiskNext.prompt.md`
  (RN-21, «A», «A2»), `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/domande-RISK.md` (Q9, Q9 bis).
- Commits: `88fd1e14e`, `0286f95a5`, `45132a820`, `43391177e` (RN-21); `724d4fbc1`, `c09de3ccb` («A»); `3da5efd5d` («A2»);
  `9badf205e` (U25); `9d2b93448` (D-24).

## Source files

| Role | Path |
|------|------|
| The reader's rate (store) | `frontend/src/lib/features/risk/riskFreeRateStore.svelte.ts` |
| Pure helpers (parameters, used rate, `…WithRate` keys) | `frontend/src/lib/features/risk/riskFreeRate.ts` |
| The field | `frontend/src/lib/features/risk/RiskFreeRateField.svelte` |
| Beside «Compared with» | `frontend/src/lib/features/risk/levels/L3Benchmark.svelte` |
| On one asset, in the header | `frontend/src/lib/features/risk/levels/RiskPanelHeader.svelte` |
| The lab | `frontend/src/lib/features/risk/AssetSetRiskPanel.svelte` |
| Signals bound to the rate; `readsRiskFreeRate` | `frontend/src/lib/features/signals/requestBuilder.ts` |
| Rate signals (`x-control: "risk_free_rate"`) | `backend/app/services/signal_plugins/rolling_sharpe/plugin.py`, `backend/app/services/signal_plugins/rolling_downside_deviation/plugin.py`, `backend/app/services/signal_plugins/rolling_omega/plugin.py` |
| Re-ask on change: Asset Detail and asset list | `frontend/src/routes/(app)/assets/[id]/+page.svelte`, `frontend/src/routes/(app)/assets/+page.svelte` |
