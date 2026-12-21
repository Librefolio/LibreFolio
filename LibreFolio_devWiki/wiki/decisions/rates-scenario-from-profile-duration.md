---
title: "Rates up or down on one bond: −D_mod × Δy from the asset profile's modified duration, offered when the profile has one, never by type"
category: decision
status: resolved
date: 2026-11-18
tags: [backend, frontend, risk, stress, bonds, duration, asset-profile, financial-math, release-1.4, project-70]
related:
  - features/F-113
  - features/F-110
  - entities/asset-profile-enrichers
  - decisions/financial-math-one-home
  - sources/project70-80-risk-allocation-mechanical-1-4
---

# Decision: the rates scenario of an asset reads the profile's modified duration

## Context

Q19 D of project 70 proposed a «rates rising» scenario for bonds in the Asset Detail's «What if…?», from the duration
the profile reads from Borsa Italiana (project 68): a bond with duration 1.8, rates +1 point → price about −1.8 %. The
developer approved it on 12/11/2026, as the last lot, after project 68's duration data. RN-25 built it on 18/11/2026;
the consultant's decisions of the same day shaped it.

## Options Considered

1. **Offer the tool by asset type** (every `BOND`), whether or not a duration is known.
2. **Offer it when the profile holds a modified duration**, whatever the type, and say plainly when a bond has none.
3. **Rates rising only**, as Q19 named it, or rising and falling.
4. Scope: one asset only, or also the portfolio and the broker (a weighted sum over the bonds held).

## Decision

Options 2, both directions, one asset:

- **The formula has one home**: `financial_math/bond_duration.py`, `duration_price_change(D_mod, Δy) = −D_mod × Δy`,
  first order. A negative or non-finite duration is refused; `−0.0` is returned as `0.0` (it would read as a loss).
- **A risk analytic of its own**, `rate_shock` (`risk_plugins/rate_shock/`): asset scope, moves within 2 points; without
  a duration it answers `data_unavailable` with `no_modified_duration`. The duration reaches the risk context through
  `load_asset_classifications`, read from the first profile reading without cuts, so the day of the reading stays.
- **No price series**: `reads_no_price_series(plan)` and `reads_asset_profile(plan)` (`risk/plan.py`) name the analytics
  that read the profile and no prices, instead of reusing `is_hypothetical_plan`.
- **Up and down** by 0.5, 1 and 2 points (`RATE_SHOCK_STEPS`), with a mirrored sentence; the money on the reader's
  position; always the source and the day of the duration; the first-order caveat.
- **Availability** (`rateShockAvailability`): the tool when the profile has the duration; on a `BOND` without one, a
  single line «no duration in the profile» linking to the Profile tab; on other types, nothing.
- **Staleness from the profile, not a threshold of ours** (D1c, 19/11): project 68 sends `duration_confirmed_on` and
  `duration_stale` (a volatile entry unconfirmed for more than 30 days); `L4Rates.svelte` then adds «Duration confirmed
  on …, not up to date» in the warning role.
- **The source is named by the enricher** (`levels/l4/durationSource.ts`), not by the price-provider cache, which has no
  enrichers.

## Consequences

- Convexity stays out (a large move is overstated up and understated down) until a source gives it; the portfolio and
  broker version waits in the journal's future list, with a rule to name holdings without a duration.
- The OpenAPI client generator typed the new output as a bare `z.ZodType`, breaking the discriminated union:
  `rate_shock`'s output joined the lists of `fix-openapi-discriminators.mjs`.
- The seed data give one Italian government bond a duration and leave another without, so both branches have an E2E.

## Links
- [[features/F-113]] — the Asset Detail risk tab; [[features/F-110]] — the engine.
- [[entities/asset-profile-enrichers]] — where the duration and its freshness come from.
- [[decisions/financial-math-one-home]] — the formula's home.
- Commits: `6b366a44b` (the scenario), `028e232a0` (D1c), `67ae82f09` and `8858c4a1e` (docs).
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/70_riskNext/plan-phase02RiskNext.prompt.md` (RN-25, D1c).

## Source files

| Role | Path |
|------|------|
| The formula | `backend/app/services/financial_math/bond_duration.py` |
| The analytic | `backend/app/services/risk_plugins/rate_shock/plugin.py` |
| Analytics without price series | `backend/app/services/risk/plan.py` |
| The tool | `frontend/src/lib/features/risk/levels/l4/L4Rates.svelte` |
| The duration's source name | `frontend/src/lib/features/risk/levels/l4/durationSource.ts` |
| Discriminated-union fix of the client | `frontend/scripts/fix-openapi-discriminators.mjs` |
