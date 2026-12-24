---
title: "Planner: the same request can publish a different plan at each call — three random seeds, and a canonical tie-break that does not always close"
category: problem
status: accepted
date: 2026-12-04
tags: [backend, pac-allocator, rebalancer, planner, scip, seeds, determinism, reproducibility, release-1.4, project-67]
related:
  - features/F-108
  - features/F-107
  - decisions/planner-one-score-objective
  - decisions/pac-scip-searches-exact-replay-certifies
  - sources/project67-rebalancer-2026-11
---

# Problem: same data, not always the same plan

## Symptom
Until 04/12/2026 the PAC user page (`mkdocs_src/docs/user/tools/pac-allocator/index.en.md`) and the Rebalancer's proof
help (`proof.sameData`) said that a search ending by itself gives the same plan for the same data, while the engine
developer page, written on the code, said two calls of the same request «are not guaranteed to publish the same plan».
A measurement settled which one holds (project 67, measurement (a), 04/12/2026): ten calls per request, real random
seeds, 30 s per search.

- **Seven small cases** (five PAC, three of them with a conversion or a second funding source; two Rebalancer, one of
  them a no-operation plan): one plan each, ten times out of ten. Their canonical tie-break was `closed`.
- **The G5 browser request** (`rebalancer_plan_request.g5-browser.2-0-0.json`), with «Balanced» and with «Target
  first»: **ten different plans out of ten**. The orders were the same every time (four lines on one Broker); only the
  EUR→USD conversion and one transfer moved, by 0.24 to 0.55 €, and the score by less than a cent. The canonical
  tie-break was `rejected`.

## Root Cause
What the code does: every request runs three searches with fresh random seeds (`seed_runs.fresh_seeds`; fixed seeds
only in test mode, `LIBREFOLIO_PLANNER_SEEDS`), and the merge publishes the lowest first-stage value among the runs
(`proof.merge_seeded_runs`).

What was observed, not proven as a mechanism: over nine cases, a `closed` canonical tie-break went with one plan and a
`rejected` one with ten (`not_applied` did not occur). On G5 «Balanced» SCIP's own values of the different runs agree
to 8.8e-7 €: SCIP sees one optimum, and the cents appear in the exact accounting of the plan each run returns. The
reading is that when the canonical tie-break does not close, nothing picks among the near-equal plans and the seed
does.

Two related facts from the same measurement: the stage's own band is never, alone, what decides — on «Target first»
the spread sits inside the relative tolerance; and one control call on G5 ended by itself but `not_proven`
(`allocation.proof_not_confirmed`).

## Solution
Accepted: the developer's answers of 04/12/2026 (project 67, D-7 and D-7b) changed what the product says, not what the
engine does. Two decisions:

- **The user texts** (`proof.sameData` in four languages, the `ProofPanel` default, the PAC user page) carry the
  developer's sentence: with the same data, a search that closes proves an optimal plan; if several plans have the same
  final score, it shows one of them, which can change from one search to the next. The PAC page adds why (each search
  starts from new random starting points) and a `??? info` box on why an optimum is not always unique (commits
  `17046abf4`, `606671071`, then `53079b087`, `05a4b58ad`). The sentence says «the same final score», while on G5 the
  scores differed by less than a cent: D-7 first added a clause on the solver's margin, and D-7b took it out on
  purpose, the developer calling that cent hair-splitting («lana caprina»).
  *Update of 09/12/2026 (D-7c, `f121aacbc`):* `proof.sameData` is now one sentence, the developer's: «With the same
  data, no plan beats the score of a «Proven optimal» plan, within the solver's small calculation margin.» The clause
  on ties is gone; the solver's margin is back in the sentence.
- **The Tool platform's flag**: `plan` is declared `deterministic=False`; `preview`, which runs no search, stays
  `deterministic=True` (commit `328236d77`). The engine developer page says the same.
- **The engine's docstrings** already said it (lot X: `build_stop_reason`, `plan_pac_allocation`): the plan is unique
  only when the canonical tie-break is `closed`.

*Release 1.5 narrows the case*: a plan cut by the time limit now gets its tie-breaks in a finishing pass, with its orders
held ([[problems/planner-limit-cut-plan-kept-useless-moves]]). The G5 measurement above was not repeated.

## Prevention
Before a text promises «the same plan for the same data», check `score.tie_breaks` on a large real request, not only on
small fixtures: small cases close their tie-breaks and hide the spread. A Tool operation whose engine draws fresh seeds
is declared `deterministic=False`.

## Impact
On G5, cents on one conversion and one transfer, with the same purchases. No wrong plan: each published plan is
certified by the exact replay. The cost is trust, if a user calculates twice and compares.

## Source files

| Role | Path |
|------|------|
| Seeds per request | `backend/app/services/pac_allocator/seed_runs.py`, `backend/app/services/pac_allocator/planner.py` |
| Test-mode seeds | `backend/app/config/planner.py` |
| Merge of the runs | `backend/app/services/pac_allocator/proof.py` |
| Stop reason text | `backend/app/services/pac_allocator/planner_report.py` |
| G5 request | `backend/test_scripts/fixtures/pac_allocator/rebalancer_plan_request.g5-browser.2-0-0.json` |
| `deterministic` flag | `backend/app/schemas/tools.py`, `backend/app/services/tool_plugins/pac_allocator/plugin.py` |
| Proof text | `frontend/src/lib/features/tools/portfolio-rebalancer/i18n/en.json` (`proof.sameData`), `frontend/src/lib/features/tools/pac-allocator/planner/result/ProofPanel.svelte` |
| User page | `mkdocs_src/docs/user/tools/pac-allocator/index.en.md` |
| Measurement | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` («Misura (a)») |
