---
title: "Planner: limits on target entries — a minimum and a maximum as an amount or a share, three checks before the calculation, and «Required purchase» removed so that «no solution» can name the limits"
category: decision
status: resolved
date: 2026-11-13
tags: [backend, frontend, pac-allocator, rebalancer, planner, limits, infeasibility, validation, contract, release-1.4, project-67]
related:
  - features/F-107
  - features/F-108
  - decisions/pac-contract-compacted-before-release
  - decisions/planner-continuous-money-reserve-and-wide-model
  - problems/planner-cash-with-no-road-stopped-the-plan
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: limits on target entries

## Context

Project 67 gave both planner Tools a minimum and a maximum on each entry's final value (an Asset, or a Broker's cash in
one currency). Two questions came with it: how a user writes a limit, and how the result can say that **the limits** are
why there is no plan. Until 1.3 a PAC route could also carry a «Required purchase» (`required_minimum`), a second way to
oblige money onto an Asset.

## Options Considered

- **Writing a limit**: a window or selector per entry (rejected, M1); two text fields in a «Limits» column, empty = no
  limit (chosen, M1), as an **amount** or a **percentage of the plan's total** (M17).
- **Knowing that the limits are the cause**: a second, feasibility-only search without the limits (M2, superseded); or
  make «do nothing» always feasible without limits, so that an infeasible model with limits is the limits' fault (M20).
- **Obliging a purchase**: keep «Required purchase» on the route beside the route's «Minimum purchase» (M16, two help
  texts against each other) or keep one field per side and use the entry's minimum (M19).

## Decision

From the developer's mockup rounds of 11/11/2026 (`decisioni-REB.md` §7.1–7.3):

- **M17 — amount or share.** A limit is `{kind: "amount"}` in the valuation currency or `{kind: "share"}`, a fraction of
  the Tool's reference: in the PAC the money the plan can reach (`fixed_reference`, the total shown at the head of the
  Targets step), in the Rebalancer `F`, everything that enters the plan (`request.PlannerEntryLimitInput`). A cash cell can
  have limits too; in the PAC a cash entry had limits only, until 1.5 gave it
  a target weight too ([[decisions/pac-cash-as-a-target]]).
- **M19 — «Required purchase» is removed** from both Tools, interface and contract (`70bbcd89a`, `7a0cc05ed`,
  13/11/2026). A route keeps its «Minimum purchase», which applies only **if** the plan buys on that route. Who wants to
  oblige a purchase sets a minimum on the Asset's target. The developer: «ora è molto più sensato» (M34).
- **M20 — the limits name themselves.** With no required minimum, doing nothing is always a valid plan without limits.
  So when the model is infeasible and the request has limits, **the limits are the cause**: no second search. The planner
  publishes `limited_entries`, and the result reads «No solution with these limits» and lists each limit. The
  `SolverInfeasibilityContradictedError` guard keeps the premise honest.
- **Three checks before the calculation** (`limits.py`, `02f263398`): a minimum above its maximum; minimums above 100 %
  in all or above the money the plan has; a maximum below what is already held. Each returns the entries that cause it.
  Since R1-E (`06759d2e8`) the Targets step shows the **backend's** verdict, carried by the `preview` operation in
  `limit_problems` (three closed codes), with both figures the check used. The rule of those checks: **a check before
  the calculation must never be stricter than reality** (it counts no-road cash a conversion can reach —
  [[problems/planner-cash-with-no-road-stopped-the-plan]]).
- **Three outcomes are worded apart**, because only one is a proof:
  - proven infeasible with limits → «No solution with these limits», listed;
  - a search that ran out of time without a plan → «This is not a proof that no plan exists»;
  - a search that ended with no plan the exact replay accepts (a wide-model plan refused, lot ZB; or the plan the
    search held for want of another, R1-A) → «The search ended without a plan that can be carried out within these
    limits. This is not a proof that no plan exists.» — stop reason `completed`, so «before the limit» would be false.
- A limit band too narrow for the rounding is the wide model's case, with a cent note —
  [[decisions/planner-continuous-money-reserve-and-wide-model]].

## Consequences

- The PAC contract moved to `2.0.0` without `required_minimum` (CHANGELOG, Breaking changes): unreleased between 1.3 and
  1.4, so no second version ([[decisions/pac-contract-compacted-before-release]]).
- An infeasible PAC request without limits is now a contradiction the engine flags, never a verdict.
- The Review and the summary count the entries with a limit; the plan answers `invalid` while a check fails, the
  preview still counts.
- `limited_entries` is internal: «no solution» names entries only when it is proven, never after a timeout.

## Source files

| Role | Path |
|------|------|
| Limit resolution and the three checks | `backend/app/services/pac_allocator/limits.py`, `backend/app/services/pac_allocator/evaluation/limits.py` |
| Limit inputs (amount, share) | `backend/app/schemas/pac_allocator/request.py` |
| `limit_problems` on the preview | `backend/app/schemas/pac_allocator/preview.py`, `backend/app/services/pac_allocator/preview.py` |
| `limited_entries`, R1-A «no plan» | `backend/app/services/pac_allocator/planner.py` |
| Limit rows in SCIP | `backend/app/services/pac_allocator/constraints/limits.py` |
| Targets step checks | `frontend/src/lib/features/tools/pac-allocator/planner/shared/LimitProblems.svelte` |
| E2E | `frontend/e2e/tools/rebalancer-limits-banner.spec.ts` |
| Decisions M1, M2, M16–M20, M34 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/decisioni-REB.md` |
