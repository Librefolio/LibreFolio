---
title: "Planner: «Proven optimal» needs two searches; «Local optimum (within X)» shows how far the best plan can still be, from the second-highest usable bound; a numerical error is a note, not a failure"
category: decision
status: resolved
date: 2026-11-17
tags: [backend, frontend, pac-allocator, rebalancer, planner, scip, proof, margin, seeds, release-1.4, project-67]
related:
  - features/F-108
  - features/F-107
  - decisions/pac-scip-searches-exact-replay-certifies
  - problems/planner-same-request-different-plans
  - problems/planner-proven-plan-read-as-time-limit
  - decisions/planner-continuous-money-reserve-and-wide-model
  - decisions/planner-search-time-turns-by-usable-cpus
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: what the proof badge says

## Context

Since 1.4 both planner Tools run three searches with fresh random seeds and merge them (`proof.merge_seeded_runs`,
[[decisions/pac-scip-searches-exact-replay-certifies]]): a plan is proven only when at least two closed runs agree on it.
A plan not proven used to read «Optimality not proven», which says nothing about how good it is, although the runs'
lower bounds (SCIP's dual of the first stage) say something. The developer, 17/11/2026: «userei la dicitura ottimo
dimostrato e ottimo locale, mettendo nell'ottimo locale tra parentesi il margine +- entro cui l'ottimo vero dovrebbe
stare».

## Options Considered

The consultant measured three choices of bound on 222 not-proven triples of the reference battery (`REB-MARGIN-rule.md`):

| Bound used for L | Margins that lied | Median margin at 30 s | Largest |
|---|---|---|---|
| the highest usable | 0 of 222 | 0.00 € (64 % read 0.00) | 7.74 € |
| **the second-highest usable** | **0 of 222** | **0.14 €** | 15.59 € |
| the lowest usable | 0 of 222 | 1.52 € | 54.43 € |

The highest bound would contradict the label: in 64 % of the cases one run closed, nobody confirmed it, and the badge
would read «within 0.00».

## Decision

Lot MG (`d698744a0`, `532ed1163`, 17/11/2026), rule in `proof.seeded_margin`:

| The plan | The badge |
|---|---|
| proven by the three-run rule | «Proven optimal» |
| not proven, two usable bounds | «Local optimum (within X)» |
| not proven, fewer than two usable bounds, or a plan of the wide model | «Local optimum» |

- **margin = V − L.** `V` is the published plan's first-stage value as the solver sees it; `L` is the **second-highest**
  usable bound of the three runs: a bound counts when two searches say it, as the proof does. A bound above `V` beyond the
  agreement band is refuted by the plan itself and dropped.
- **One-sided.** The plan exists, so the best plan can only be equal or better: the developer's «±» became «within».
- **Unit and rounding.** Always the valuation currency, rounded **up** to its minor unit, never 0.00 (a margin at most
  zero reads one minor unit, `planner._margin_money`). On «Target first» the first stage is `target_distance`; the margin
  is scaled to the distance figure the score already shows.
- **The help keeps «should»**: «The best possible plan should be at most {margin} better than this one: the solver's own
  bounds say so, and they are not a proof.» SCIP's bounds have been wrong before (five closures in 327 runs, up to 1.21 €
  above the true optimum).
- **A plan of the wide model** never gets a margin: its bounds belong to another model
  ([[decisions/planner-continuous-money-reserve-and-wide-model]]).

**A numerical error is a note** (lot SE, `3d4a81a9e`, 16/11/2026). On G5, seed 5 met SCIP's «unresolved numerical
troubles in LP» inside a tie-break. `solver._optimize` treats any SCIP error as data: the stage reads `solver_error`, the
cascade stops on the best plan held, the exact replay still referees it, and the result carries
`allocation.solver_numerical_error` (warning): «the plan is valid and can be carried out, and a better one may exist».
With no plan held yet it raises `SolverStageError`, an `execution_failed` the log names by class.

## Consequences

- The badge says what the searches know, in money. On G5-sized requests most margins are cents; on large synthetic
  requests (28+ Assets on two Brokers) no run closes and the bound sits tens of euros below the plan
  (`REB-SIZE-table.md`) — [[decisions/planner-search-time-turns-by-usable-cpus]].
- With searches in turns on one or two CPUs, the second bound is whatever a shorter run reached: margins can be larger
  there (not measured).
- The merge's log line «Rebalancer seeded runs» names each run's origin, closed state, seconds and failure, never a value,
  a bound or the margin (lot LOGS): they are money of the user's portfolio.
- *Release 1.5*: two agreeing searches do not protect from an error all of them share. Three false bounds of SCIP reached
  the «Proven optimal» badge until each got its cure ([[problems/scip-false-proof-three-causes]]).
- *Release 1.5*: on a plan not proven the page also offers to keep searching
  ([[decisions/planner-pause-between-search-rounds]]).
- «Optimality not proven» survives only for a result with **no** plan (`noPlanNotProven`).
- The proof's «same data» sentence is separate — [[problems/planner-same-request-different-plans]].

## Source files

| Role | Path |
|------|------|
| Merge, margin rule | `backend/app/services/pac_allocator/proof.py` |
| Margin in money, merged report, log line | `backend/app/services/pac_allocator/planner.py` |
| Solver error as data | `backend/app/services/pac_allocator/solver.py` |
| Issue `allocation.solver_numerical_error` | `backend/app/services/pac_allocator/issues.py` |
| Badge and help texts | `frontend/src/lib/features/tools/pac-allocator/i18n/en.json` |
| Proof tests | `backend/test_scripts/test_services/test_pac_planner_proof.py`, `backend/test_scripts/test_services/test_pac_planner_seeds.py` |
| Specification §16.18 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/specifica-REB.md` |
