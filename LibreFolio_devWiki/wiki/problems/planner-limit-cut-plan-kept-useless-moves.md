---
title: "Planner: a plan cut by the time limit kept useless transfers and a tax reserve in the wrong currency — the tie-breaks never ran; a finishing pass with the orders held settles them"
category: problem
status: resolved
date: 2026-12-22
tags: [backend, pac-allocator, rebalancer, planner, scip, tie-break, transfers, tax, release-1.5]
related:
  - features/F-107
  - features/F-108
  - decisions/planner-one-score-objective
  - decisions/rebalancer-invest-and-sell-taxes-in-the-plan
  - decisions/planner-pause-between-search-rounds
  - problems/planner-same-request-different-plans
  - problems/planner-proven-plan-read-as-time-limit
  - sources/release-1.5-planner-2026-12
---

# Problem: good orders, untidy money

## Symptom

On larger plans with sales, the result moved money for no reason: a transfer of dollars whose only use was to be set aside
for a tax due in euros, on a Broker that worked only in euros, or a transfer of one cent. The orders were right.

## Root Cause

Two gaps, one on top of the other:

1. **No tie-break looked at the reserve.** Where a declared tax can stay in more than one account, plans with the same
   score differ only in where it sits. The last tie-break happened to prefer converted money.
2. **The tie-breaks rarely ran.** A search that stops at its limit is still on the score. The stages after it, «fewer
   operations» included, had three seconds on the whole model and did not close. So the first gap alone, once fixed,
   would have changed nothing on the plans where users see it.

The first explanation was rounding (the score of the two plans differing by a cent). It was checked before writing code and
was true for one case in four.

## Solution

- **A tie-break, `reserve_outside_sales`** (`4a1240e25`): with the same score and the same number of operations, the tax set
  aside stays in the account and currency of the sales that owe it. The stage exists only if a declared tax has a choice of
  account, so every other model is unchanged.
- **A finishing pass** (`f948fbb6b`, `refinement.py`): the orders found are held, and the same solver runs the same model
  again. With the orders fixed the model is small and settles deposits, conversions, transfers and reserve in 0.2–0.4 s.

```mermaid
flowchart LR
    S["Search cut by its limit"] --> P["Plan sent at once"]
    P --> F["Finishing pass:<br/>orders held, at most 2 s"]
    F -->|better, exact arithmetic| N["Finished plan"]
    F -->|not better, no time, or failed| K["Plan as found"]
```

Its limits are the point of the design:

- it never moves an order, and never returns a plan worse than the one found;
- it proves nothing: label, bounds and margin stay those of the search. A finished plan **below** a bound SCIP had closed
  refutes that bound, and the plan is published as not proven;
- the search sends its plan **before** the pass starts, so a pass that fails or is stopped loses nothing.

`implementation_version` rose to `2.1.1`: plans cut by the limit change, in both Tools.

## Prevention

- An objective stage that runs last runs only when there is time. If its effect is visible to the user, it needs time of its
  own.
- When two plans have the same score, ask which one the user would find odd, and give that choice a stage.

**Accepted remainder**: one cent of transfer can survive when the solver's prudence on rounding makes the tidier plan cost
0.002 € more in its own score.

## Source files

| Role | Path |
|------|------|
| Finishing pass | `backend/app/services/pac_allocator/refinement.py` |
| When it runs, its deadline | `backend/app/services/pac_allocator/planner.py` |
| Plan sent before the pass | `backend/app/services/pac_allocator/seed_runs.py` |
| Reserve stage | `backend/app/services/pac_allocator/objectives.py`, `backend/app/services/pac_allocator/evaluation/taxes.py` |
| Tests | `backend/test_scripts/test_services/test_pac_planner_refinement.py`, `backend/test_scripts/test_services/test_pac_planner_taxes.py` |
| Developer page | `mkdocs_src/docs/developer/backend/pac_allocator/solving.md` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md` |
