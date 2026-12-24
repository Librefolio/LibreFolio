---
title: "Planner: a false «Proven optimal» — three separate errors inside SCIP (an aggregation cut, a line through one integer, a distance below its tolerance), none visible from the vote of three searches"
category: problem
status: workaround
date: 2026-12-23
tags: [backend, pac-allocator, rebalancer, planner, scip, floating-point, tolerance, proof, cuts, release-1.5]
related:
  - features/F-107
  - features/F-108
  - problems/pac-scip-tolerance-misreported-proof
  - decisions/planner-proof-labels-local-optimum-margin
  - decisions/planner-one-score-objective
  - decisions/pac-scip-searches-exact-replay-certifies
  - decisions/rebalancer-cash-rule-one-balance-per-cell
  - sources/release-1.5-planner-2026-12
---

# Problem: «Proven optimal» on a plan that is not the best

## Symptom

Measuring the Rebalancer with sales (22/12/2026), a plan was published as «Proven optimal» although a better one existed,
and the exact check accepted both. On one invented portfolio of about 125 000 € the plan bought about 52 € less of two
Assets. It was seen mostly with «Target first» and large amounts, but also on ordinary portfolios of a few thousand euros
(on one of them about once in 1 300 calculations, by tens of cents). The PAC released in 1.4 had it too, on very large orders.

It is a different defect from [[problems/pac-scip-tolerance-misreported-proof]]: there our code read SCIP's numbers too
literally; here SCIP's own **lower bound** is false, so nothing downstream can notice.

## Root Cause

Three independent errors in the solver (SCIP 10.0, PySCIPOpt 6.2.1), found one behind the other:

| | What goes wrong | Where it was seen |
|---|---|---|
| 1. A false cut | The aggregation separator adds cuts (inequalities every valid plan should respect). With orders counted in hundreds of thousands of steps, one asked a yes/no variable to be at least 1.001. Nothing can satisfy it, so SCIP closes the search on the plan it holds, «optimal». | both Tools, large amounts in cents |
| 2. A line through one point | For the square of a whole-number variable, the convex handler draws a line through the two integers around the current value. About 1e-9 above an integer, rounding takes the same integer twice: the line loses its variable and becomes «the square is at least what it is here», everywhere. | Rebalancer, an ordinary sale with taxes |
| 3. A distance below the tolerance | «Target first» minimises `D/R`, a very small number spread over orders of 100 000 steps. SCIP's tolerance is 1e-7 per step: a relaxation came back «optimal» at 0.0131 when its optimum was 0, and became a false bound. | Rebalancer, ordinary portfolios |

## Solution

Each cure is as narrow as the proofs allow, because a cure that is too wide loses true proofs:

| Cause | Rebalancer | PAC |
|---|---|---|
| 1 | aggregation separator off, always | off only when the largest order can count 100 000 steps or more (`LARGE_ORDER_STEPS`) |
| 2 | fidelity levels: the residual is marked so that SCIP does not replace it with the order; «Target first»: the convex handler is off | — |
| 3 | «Target first»: the stage is `1000·D/R` inside the solver (`_DISTANCE_UNITS`), and no published figure carries the factor | — |

- **Why a threshold in the PAC.** Without the separator an ordinary case (five ETFs on two Brokers, no fees) went from 0.66
  to 9.2 s. The smallest wrong PAC had an order of 472 000 steps. Deposits and conversions do not count: they are always in
  cents, so 1 000 € would already pass the threshold. Above the threshold the cure has a price: fewer PAC plans are proven
  (from 690 to 484 of 800 groups of three searches with «Target first», on the invented grid).
- **Why two cures for cause 2.** Without the handler, «Balanced» lost one proof in two; with the mark, «Target first»
  had three times as many proofs withdrawn by the exact check.
- **Still open: the PAC with «Target first»** can publish a false proof on small amounts bought in cents, when the same ETF
  can be bought from two Brokers. A second, independent proof before the label is decided, not built yet.

## Prevention

- **A vote does not catch a wrong solver.** Three searches with different seeds share the same code. In two cases the
  false plan won the vote 4 % and 38 % of the times.
- **What «proven» promises**: the best plan the model can write, within SCIP's tolerance and the prudence on rounding. The
  tolerance grows with the money of the plan, about `√(1e-6 × money)`: 0.16 € on 24 000 €, 0.45 € on 200 000 €.
- **A clean set of cases does not exclude it.** With 16 seeds one case looked safe; 40 new seeds showed 13 wrong searches.
- **A tighter tolerance was refused**: it cures cause 3, but doubled the time of plans with taxes in three currencies and
  filled the log with warnings.
- **A factor used only inside the solver must be removed from every figure that leaves it.** The first version of `1000·D/R`
  published a margin a thousand times too large; a test now compares the result with and without the factor.
- **How the first cause was found**: the four first hypotheses were all wrong, and one of them seemed cured by a switch.
  Switching a feature off changes the path of the search, so it can hide an error it does not cause. What settled it was a
  debugger stopped where SCIP closes the root, with the better plan at hand to ask which row excludes it.
- `test_pac_planner_soundness.py` pins it: the bound SCIP declares may not be above a plan the exact check accepts, on the
  seeds that failed. Each case was seen red without its cure.
- After an upgrade of SCIP, run that test without the cures before removing one.

## Impact

Plans a little farther from the target than possible, with a label that said otherwise. Every plan was still valid and
payable to the cent, because the exact replay certifies amounts, not optimality. After the cures a few plans are proven less
often and read «Local optimum».

## Source files

| Role | Path |
|------|------|
| Settings, threshold | `backend/app/services/pac_allocator/solver.py` |
| Mark on the residuals, distance units | `backend/app/services/pac_allocator/objectives.py` |
| Merge of the searches | `backend/app/services/pac_allocator/proof.py` |
| Soundness tests | `backend/test_scripts/test_services/test_pac_planner_soundness.py` |
| Robustness probe | `backend/test_scripts/diagnostics/pac_solver_robustness_probe.py` |
| Developer page | `mkdocs_src/docs/developer/backend/pac_allocator/solving.md` |
| Diagnosis, plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/notes/diagnosi-prova-falsa.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md` |
