---
title: "PAC allocator on the Rebalancer's engine (SLIP): the PAC is «Invest only» with no positions, declared routes and its own reference R — one engine, one result shape, two pages"
category: decision
status: resolved
date: 2026-12-03
tags: [backend, frontend, pac-allocator, rebalancer, planner, scip, architecture, contract, release-1.4, project-67]
related:
  - features/F-107
  - features/F-108
  - decisions/planner-one-score-objective
  - decisions/rebalancer-cash-rule-one-balance-per-cell
  - decisions/planner-continuous-money-reserve-and-wide-model
  - problems/planner-cash-with-no-road-stopped-the-plan
  - decisions/pac-contract-compacted-before-release
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: the PAC moves onto the common engine

## Context

Project 67 built the Rebalancer ([[features/F-108]]) on the PAC's engine, but until late November the two Tools still ran
different models: the PAC kept its 1.3 objective chain, one search, its own result shape and its own SCIP settings, with
`product == "pac"` branches in 46 places. The developer, 21/11/2026, on bringing them together: «è il momento di
riunirli»; to the five sub-choices S1–S5 and «two pages or one»: «si a tutto» and «Due pagine». On 02/12, when the
reserve was about to differ between them: «devono essere uniformi. Il PAC è un sotto-problema del Ribilanciatore, che è
un sotto-problema del Ribilanciatore con vendita, e voglio che il motore sia lo stesso».

## Options Considered

1. **Keep two engines** — every fix twice; the Rebalancer's proof work (three searches, margin, continuous money) would
   not reach the PAC.
2. **The PAC as a Rebalancer request with generated routes** — loses the PAC's declared funding routes, with their cap and
   priority (S3).
3. **The PAC as the «Invest only» problem with three differences** (SLIP, the consultant's `REB-SLIP-0` §5–§6) — chosen.

## Decision

The PAC is the planner's «Invest only» problem with three differences (`plan-phase02Step8Slip.prompt.md` §1–2):

| | Rebalancer | PAC |
|---|---|---|
| Positions | the Broker's holdings | none |
| How money moves | generated lanes under the cash rule (`constraints/pool.py`) | only the **declared** funding routes, each with a cap and a priority |
| Reference `R` for targets, distance, limits, shares | `F`, the whole wealth entering the plan | `fixed_reference`, the cash the declared routes can bring to a purchase |

Everything else is shared since SLIP-A2b (`bcfe51665`, 02/12/2026): the score `λ·D/R + C` with `C = F − W` on `F`
([[decisions/planner-one-score-objective]]); continuous money and the reserve; three seeded searches (S4 retired T7,
«the PAC stays one search»); the time rows by CPU; the merge and the margin; the same cascade and tie-breaks.

- **The request** (`dc3ed970b`, A2a): `target_fidelity` is mandatory, in the Rebalancer's three forms; `policy` stays
  `proportional`; `funding_routes` stay, with cap and priority.
- **Route priority is a tie-break** (developer, 25/11): `route_priority` sits below the score and below «fewer
  operations»; its help text says it only decides between plans with the same score.
- **No back and forth** (SLIP-A3, C3): of two opposite routes the model keeps one (SOS1 on the amounts), the replay
  refuses both used together (`dd74ebb7b`, `92cf1cd20`). The PAC has no cash rule.
- **The result has the Rebalancer's shape**, with the PAC's product rules: `transfers` and the tax lists empty,
  `funding_actions` kept, the «invested positive» check and the three empty-portfolio guards stay Rebalancer-only.
- **R = 0 is a case, not an error**: all selected cash with no road → a proven «no operation»; a maximum on that cell can
  still move it — [[problems/planner-cash-with-no-road-stopped-the-plan]].
- **The page** (SLIP-C, SLIP-D, 03/12): the PAC's Strategy step is the Rebalancer's (Proportional, the three fidelity
  levels, «Target first», «Custom», the «Maximum acceptable cost» table on the base of the targets); the result reads like
  the Rebalancer's: «Left in cash» (the developer's decision of 02/12, replacing «Not invested»), «Costs and fees» =
  `F − W`, the score in the header and the proof with the tie-breaks under it, and the Rebalancer's allocation table. An
  Asset's share is `value after / R`; under the Assets, «Free cash» and «Costs of the base» close the column at 100 % of
  `R` (coordinator, 03/12, from «the PAC behaves like the Rebalancer»). Two pages stay.

## Consequences

- One engine to fix and to prove. Done-when of SLIP, measured by the lane: on the 198 battery requests with declared
  routes, 195 proven at «Balanced» (the bar was 191); route cap, a three-Broker chain and priority behave as specified.
- Every PAC plan changed: the 24 reference values were recorded again (`15d72ed6d`). The PAC contract stays `2.0.0`,
  unreleased.
- The PAC's former objective codes left the catalogue (lot X); they remain in `ExactObjectiveCode` and two unreachable
  branches (a follow-up for 1.5).
- Unclear on screen and stated in the table's note: the PAC's cash rows with a minimum or a maximum are not parts of the
  100 %; with a one-cent top-up «Free cash» can read −0.01 €.
- A cash entry **with a weight** in the PAC was left open in 1.4. *Decided and built in 1.5, and it widens `R` to the
  money that can reach a purchase **or a cash with a weight**: [[decisions/pac-cash-as-a-target]].*
- Three absurd uses of the declared routes (a round over three Brokers, a Broker sending dollars away while converting
  others, a deposit that funds nothing) are not forbidden by a row: only the tie-break «fewer operations» removes them
  (consultant's closing, 04/12/2026). The fourth, back and forth, is closed by C3.

## Source files

| Role | Path |
|------|------|
| Plan reference `R` | `backend/app/services/pac_allocator/evaluation/limits.py`, `backend/app/services/pac_allocator/evaluation/economics.py` |
| Seeds for both Tools | `backend/app/services/pac_allocator/planner.py` |
| Declared routes, C3 | `backend/app/services/pac_allocator/constraints/funding.py` |
| Common cascade, tie-breaks | `backend/app/services/pac_allocator/objectives.py`, `backend/app/services/pac_allocator/evaluation/references.py` |
| Shared result rows | `backend/app/services/pac_allocator/rebalancer_report.py`, `backend/app/schemas/pac_allocator/results.py` |
| PAC request | `backend/app/schemas/pac_allocator/request.py` |
| SLIP tests | `backend/test_scripts/test_services/test_pac_planner_slip.py` |
| PAC Strategy step | `frontend/src/lib/features/tools/pac-allocator/planner/steps/RebalancerStrategyStep.svelte` |
| Engine developer page | `mkdocs_src/docs/developer/backend/pac_allocator/index.md` |
| SLIP plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` |
