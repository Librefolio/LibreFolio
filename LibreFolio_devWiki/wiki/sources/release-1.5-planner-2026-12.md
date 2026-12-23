---
title: "Release 1.5 (in preparation) — the planner: sales and taxes, the pause, cash as a target, smaller requests, three false proofs"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/
tags: [pac-allocator, rebalancer, planner, scip, tools, release-1.5]
related:
  - sources/project67-rebalancer-ingest-2026-12
  - features/F-106
  - features/F-107
  - features/F-108
  - decisions/rebalancer-invest-and-sell-taxes-in-the-plan
  - decisions/planner-pause-between-search-rounds
  - decisions/pac-cash-as-a-target
  - decisions/planner-compact-exposures-and-size-limits
  - problems/scip-false-proof-three-causes
  - problems/planner-limit-cut-plan-kept-useless-moves
---

# Source: the planner in release 1.5

## Summary

The planner folder of release 1.5 continues project 67 ([[sources/project67-rebalancer-ingest-2026-12]]) with what 1.4 had
left out. It holds one plan with the consultant's answers to the work in progress, a page for the developer's review, and
measurement notes. A second folder covers the split of the engine's two largest files. All measures are on invented
portfolios; code claims were checked on `d08c40d29` (23/12/2026).

## Key Takeaways

- **The Rebalancer can sell**, and the tax is a quantity of the plan, not of one sale —
  [[decisions/rebalancer-invest-and-sell-taxes-in-the-plan]].
- **An unproven plan is shown at once, and the search can go on** in both Tools; memory grows with each round because the
  search tree does — [[decisions/planner-pause-between-search-rounds]].
- **Cash can be a target in the PAC**; the plan's money now includes what can reach it — [[decisions/pac-cash-as-a-target]].
- **The request was made smaller before its limit was touched**, and the answer's limit rose —
  [[decisions/planner-compact-exposures-and-size-limits]].
- **«Proven optimal» could be false** for three reasons inside the solver — [[problems/scip-false-proof-three-causes]].
- **A plan cut by the time limit is tidied up** with its orders held —
  [[problems/planner-limit-cut-plan-kept-useless-moves]].

## The split of the engine

`models.py` and `normalize.py` became packages of small modules, and the composition of the published result left
`planner.py` for `planner_composition.py` (14/12/2026). No function changed. Two rules made it safe to prove:

- the name and the order of the fields stay as they are, because the fingerprint of a scenario is computed on its `repr`;
- the proof is a comparison of every definition before and after, plus the same results on 654 recorded cases, not only a
  green suite.

## Not in the code yet

- A second proof for the PAC with «Target first»: decided, not built yet.
- Portfolios divided by goal: studied, and postponed to 1.6.

## Source files

| Role | Path |
|------|------|
| Engine | `backend/app/services/pac_allocator/` |
| Split packages | `backend/app/services/pac_allocator/models/`, `backend/app/services/pac_allocator/normalize/`, `backend/app/services/pac_allocator/planner_composition.py` |
| Boundary tests of the split | `backend/test_scripts/test_services/test_pac_planner_engine_boundaries.py` |
| Plugin | `backend/app/services/tool_plugins/pac_allocator/plugin.py` |
| Engine developer pages | `mkdocs_src/docs/developer/backend/pac_allocator/index.md` |
| Planner plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md` |
| Review page | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/R2-revisione-developer.md` |
| Split plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/12_plannerSplit/plan-phase02PlannerSplit.prompt.md` |
