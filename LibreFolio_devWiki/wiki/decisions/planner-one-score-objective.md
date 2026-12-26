---
title: "Planner: one score, plan_score = λ·D/R + C, for both Tools — the money spent competes with the distance removed; «Target first» is the only cascade"
category: decision
status: resolved
date: 2026-11-10
tags: [backend, frontend, pac-allocator, rebalancer, planner, optimization, objective, scip, fidelity, release-1.4, project-67]
related:
  - features/F-108
  - features/F-107
  - decisions/pac-lexicographic-fixed-l2-objective
  - decisions/pac-scip-searches-exact-replay-certifies
  - problems/planner-same-request-different-plans
  - sources/project67-rebalancer-2026-11
---

# Decision: both planner Tools minimise one score

## Context

The September designs ranked plans by objectives in a chain — for the PAC a fixed-reference L2 first, then unspent
cash, route priority, cost and order rows ([[decisions/pac-lexicographic-fixed-l2-objective]]); for the Rebalancer
distance → cash → turnover → costs → orders. On 10/11/2026 the developer reopened that choice for project 67, with the
other September decisions on sales and cash (`plan-phase02Rebalancer.prompt.md` §9, «Riaperte rispetto ai design di
settembre»): «una funzione, con la fedeltà al target scelta dall'utente».

## Options Considered

1. **Objectives in a chain** — the September designs, and the PAC until 1.3.
2. **An absolute spending cap**, as a field or as a model constraint — refused by the developer (M31,
   `decisioni-REB.md` §7.3): the acceptable cost depends on how much money is in the wrong place.
3. **One function** of the distance and the money lost, weighted by a «target fidelity» the user chooses.

## Decision

Option 3: the developer, 10/11/2026; the Rebalancer's plans approved on 12/11/2026, the PAC moved onto it by SLIP
(25/11–03/12/2026). Both Tools minimise the same objective (`references._objective_codes`,
`objectives.build_objective_cascade`):

- **`plan_score = λ·D/R + C`**: `D` (`target_distance`) is the sum of the squared residuals of every entry with a
  weight, plus the uninvested money squared; `C` (`wealth_loss`) is `F − W`, the fees, spreads, margins and rounding
  the plan spends; `R` is the plan's reference — `F`, the whole wealth entering the plan, in the Rebalancer,
  `fixed_reference`, the cash the declared routes can bring to a purchase, in the PAC (`evaluation/limits.plan_reference`).
- **`λ` is the target fidelity**: «Cost-aware» 1/4, «Balanced» 1, «Faithful» 4 (`FIDELITY_LEVEL_WEIGHTS`,
  `backend/app/services/pac_allocator/models/targets.py`), or «Custom». In the Rebalancer, moving `d` misplaced euros shortens
  `D` by about `2·d²`, so a plan accepts to spend up to `2·λ·d²/F` for it: the «Maximum acceptable cost» table of its
  Strategy step (`acceptableCost.ts`, drawn by `RebalancerStrategyStep.svelte`; the backend preview gives `F` and the
  three `λ`).
- **«Target first»** is the one remaining cascade: `target_distance`, then `wealth_loss`.
- **Tie-breaks after the score**, each only among plans no worse on what precedes it: `operation_count` (fewer
  orders, deposits, conversions and transfers), `route_priority`, then the canonical tie-breaks (one integer stage per
  decision). *Since 1.5 `reserve_outside_sales` sits between the two named ones, only where a tax the plan sets aside
  could stay in more than one cell ([[problems/planner-limit-cut-plan-kept-useless-moves]]).*

## Consequences

- One trade-off, visible: in the Rebalancer the user sees in euros what a fidelity level accepts to spend.
- In SCIP each residual is a variable scaled by `1/√R` with an epigraph for its square, so the stage sums `D/R`
  directly; a band of one feasibility tolerance per quadratic row lets the three seeded runs compare their values.
  *Since 1.5 the Rebalancer's «Target first» stage is `1000·D/R` inside SCIP: `D/R` alone is so small that SCIP's
  tolerance made a false bound ([[problems/scip-false-proof-three-causes]]). The published distance does not change.*
- The score's first stage can have near-ties that the canonical tie-breaks do not always close: on a large request,
  different seeds publish plans that differ by cents ([[problems/planner-same-request-different-plans]]).
- The PAC's former codes (`fixed_l2`, `shortfall`, `explicit_cost`, `active_order_rows`) are gone from the catalogue
  (project 67, lot X); they remain only in `ExactObjectiveCode` and in two branches no request reaches (follow-up for
  1.5).

## Links
- [[features/F-108]], [[features/F-107]]
- Engine developer page, «The objective»: `mkdocs_src/docs/developer/backend/pac_allocator/index.md`
- Source: `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Rebalancer.prompt.md` (§3.1, §9),
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step2SingleObjective.prompt.md`,
  `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md`
- [[decisions/pac-on-the-common-planner-engine]], [[decisions/planner-continuous-money-reserve-and-wide-model]]

## Source files

| Role | Path |
|------|------|
| Objective codes per fidelity | `backend/app/services/pac_allocator/evaluation/references.py` |
| SCIP stages | `backend/app/services/pac_allocator/objectives.py` |
| Exact score | `backend/app/services/pac_allocator/evaluation/facts.py` |
| Plan reference `R` | `backend/app/services/pac_allocator/evaluation/limits.py` |
| `λ` per level | `backend/app/services/pac_allocator/models/targets.py` |
| «Maximum acceptable cost» table | `frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts`, `frontend/src/lib/features/tools/pac-allocator/planner/steps/RebalancerStrategyStep.svelte` |
