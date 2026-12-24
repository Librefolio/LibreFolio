---
title: "Planner: a plan whose score was proven read «not proven, time limit reached» — a tie-break of the fixed order found its face empty by one quantum of SCIP's tolerance"
category: problem
status: resolved
date: 2026-12-09
tags: [backend, pac-allocator, rebalancer, planner, scip, proof, tolerance, tie-break, stop-reason, release-1.4, project-67]
related:
  - features/F-107
  - features/F-108
  - decisions/planner-proof-labels-local-optimum-margin
  - decisions/planner-one-score-objective
  - problems/pac-scip-tolerance-misreported-proof
  - decisions/pac-on-the-common-planner-engine
  - sources/project67-rebalancer-ingest-2026-12
---

# Problem: a proven plan read «time limit reached»

## Symptom
On the 198 PAC requests of the reference battery (synthetic), run with the declared routes of SLIP, 35 plans at
«Balanced» came out not proven; the bar SLIP set, from the generated routes, was 191 proven. In the Rebalancer, two «Target first» requests read «not proven» with
the stop reason «time limit reached» after 0.2–0.4 seconds. In both cases the score itself had closed at its optimum. The
CHANGELOG's fix line: «a plan proven optimal says so […] instead of a false «time limit reached», also when a tie-break
was set aside by the exact check».

## Root Cause
Observed on **one** case in SLIP step 0 (25/11/2026; one request, one rate, one seed); the lane wrote that SCIP gives
inconsistent verdicts on the same space there, and that the tolerance is a hypothesis, not a proof:

- Stages 1–10 closed `optimal`; stage 11, a tie-break of the fixed order (`tie:fx:…`), came back `infeasible` on its face,
  and `_stop_anomaly` ended the cascade with an anomaly. With an anomaly `proof.py` never concludes `optimal_proven`.
- **The reading: a drift of one quantum.** Stage 6 found 111 918 units and pinned it; the exact replay accepted the plan. On a fresh
  model with the same earlier pins SCIP's minimum is 111 919: 111 918 sat in the prudent model only **within SCIP's
  feasibility tolerance**. Every later pin inherits the missing quantum, and at stage 11 presolve sees an empty space.
- Not the score's band: widening the score's pin to 1 % leaves the face empty; dropping any one of the score, stage 6 or
  stage 10 makes it feasible again.
- Why declared routes and not generated ones (a hypothesis): declared routes tie the cash to the cent (caps, selected
  cash), and the model lives on the edge of the tolerance.

The two «Target first» requests (REB-MEASURE, 05/12/2026) were the same empty face after a **named** tie-break that SCIP
closed and the exact comparison rejected (rule D4: a tie-break's plan is kept only if no worse, exactly, on what
precedes it). That case lay outside the first repair, and `build_stop_reason` translated the unfinished stage into
`time_limit`.

## Solution
Two repairs to one rule, `solver._empty_fixed_order_face` (the consultant's rule, `REB-SLIP-0` §11):

1. **SLIP-P** (`890cf9e0a`, `a3e54dec3`, 01/12/2026). A stage whose face is empty is **left open, not an anomaly**, only
   when all of these hold: it is a tie-break of the fixed order (`tie:`), the stages «fewer operations» and «route
   priority» mean something to the user and keep the anomaly; SCIP said `infeasible` (any other unexpected status stays an
   anomaly); every named stage closed at its optimum; the plan held passed its exact replay. The stage carries
   `empty_face` and reads unfinished; the contract's `canonical` tie-break reads **`not_applied`**; the stop reason is
   `completed`; one log line replaces the anomaly. The score says nothing about the fixed order, so its proof stands.
   - The developer (D-8, 25/11): «ottimo dimostrato» on those plans «se è vero». An independent check for each of the
     33 plans: the lower bound without SCIP equals the score without rounding, and `J` exceeds it exactly by its
     published rounding. On the 198 requests: 990 of 990 labels as predicted, no plan changed, no proof lost.
2. **Option (a) of REB-MEASURE point 1** (`bdab79a61`, `ce18b04d6`, the developer's decision of 09/12/2026). A named
   tie-break that SCIP closed and the exact comparison rejected **counts as closed**: the cascade kept the plan before
   it, which is what the score's proof is about. The schema (`_validate_tie_break_statuses`) accepts the fixed order
   `not_applied` after named tie-breaks `closed` or `rejected`, never with no named tie-break at all. The two «Target
   first» requests now read «Proven optimal», stop `completed`, with the same plan.

## Prevention
- A stage's emptiness after earlier pins is a pin/tolerance fact, never a verdict on the scenario. Before calling it an
  anomaly, ask whether the stage carries any meaning for the user.
- When a stop reason is derived from stage statuses, test the case «closed, then rejected, then empty»: the first
  repair missed it and the result read a time limit that never happened.
- The opposite error, «Proven optimal» on a plan that is not the best, is [[problems/scip-false-proof-three-causes]] (1.5).
- Still open after 1.4: three «Balanced» requests of 198 stay not proven for another reason (the plan SCIP held spends a
  few thousandths of the reserve, or SCIP's point sits 6.6e-5 below the model), and 61 «Target first» requests are not
  proven, 55 of them with the signature of «fewer operations», cause not separated.

## Source files

| Role | Path |
|------|------|
| Empty face rule, `_stop_anomaly` | `backend/app/services/pac_allocator/solver.py` |
| Stop reason | `backend/app/services/pac_allocator/planner_report.py` |
| Tie-break statuses on the wire | `backend/app/services/pac_allocator/rebalancer_report.py`, `backend/app/schemas/pac_allocator/results.py`, `backend/app/schemas/pac_allocator/rows.py` |
| Tests | `backend/test_scripts/test_services/test_pac_planner_solver.py`, `backend/test_scripts/test_services/test_pac_planner_cents_outside.py`, `backend/test_scripts/test_services/test_pac_planner_report.py` |
| SLIP plan, step 0, P, REB-MEASURE | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` |
