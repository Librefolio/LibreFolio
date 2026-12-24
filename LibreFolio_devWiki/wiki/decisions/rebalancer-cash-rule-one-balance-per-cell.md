---
title: "Rebalancer: the cash rule — converted money never travels, one signed balance per cell, so every plan can be carried out in order"
category: decision
status: resolved
date: 2026-11-16
tags: [backend, rebalancer, planner, scip, cash, transfers, fx, executability, release-1.4, project-67]
related:
  - features/F-108
  - decisions/planner-continuous-money-reserve-and-wide-model
  - decisions/pac-on-the-common-planner-engine
  - decisions/pac-fx-one-rate-map-direct-conversions
  - problems/planner-cash-with-no-road-stopped-the-plan
  - sources/project67-rebalancer-ingest-2026-12
---

# Decision: the Rebalancer's cash rule

## Context

The Rebalancer ([[features/F-108]]) generates its own transfer lanes: any Broker's cash may go to any other Broker, in
any currency. A model that checks only the final balance of each cell (Broker × currency) lets cash go round at no cost
when transfers are free and the spread is the same everywhere: two opposite conversions and two transfers that leave
every final balance unchanged. Lot S1 of project 67 (16/11/2026) met it on the G5 fixture: in a prototype, 5 of 11 S1
plans failed the engine's step counter (`plan_sequence.assert_executable`), one of them sending dollars from Broker 1 to
Broker 2 and back in the same plan. Such a plan has no order of steps every balance can pay.

## Options Considered

1. **S1 as it was** — one decision per transfer lane; refused plans exist at HEAD too.
2. **A fixed rule on how cash moves** (the consultant's, agreed in words with the developer on 16/11/2026) — chosen.

## Decision

Three rules (`specifica-REB.md` §16.2; journal note `notes/regola-cassa-eseguibilita.md`):

| Rule | In words | In the model |
|------|----------|--------------|
| R1 | Each Broker uses its own money first | a cell that receives a conversion sends nothing to another Broker |
| R2 | Money travels only in the currency it already has: the Broker that spends it converts it | a cell sends at most its **original** money (its cash at the start, its deposits) |
| R3 | What is left stays where it is | no row: the tie-break «fewer operations» decides |

Instead of one variable per lane, each cell has **one signed integer**, `pool_net` (minor units, positive receives,
negative sends), and the balances of one currency add up to zero (`constraints/pool.py`, commit `dfc0c9a52`). A number
is never both positive and negative, so «back and forth» in one currency cannot be written. The lanes stay in the view
for the replay, the report and the step counter; SCIP holds them at zero and `derive_transfer_quanta` sets them from the
balances when the candidate is read. The exact replay checks the same rule as `TRANSFER_NO_RELAY`.

**Why every plan becomes executable.** Transfers first (they move only original money, which the sender holds from the
start), then conversions (with the existing `FX_NO_RELAY`, a cell that sends a conversion waits for no other
conversion), then purchases. A cycle needs converted money to travel, and R2 forbids it. R1 is not needed for this; it
removes useless exchanges.

*Since 1.5 the plan can also sell* ([[decisions/rebalancer-invest-and-sell-taxes-in-the-plan]]): what a sale brings counts
as the cell's own money, so it can travel (`4a0d7538e`). The step counter puts sales right after the deposits, and each next
step is the first one the balances can pay.

**A conversion into a cash cell.** Because converted money never travels, a cash entry in another currency can be filled
only by a conversion on its own Broker: `reachability.fx_decision_specs` also opens a conversion towards a cash cell
with a weight or a minimum, not only towards a purchase. A **maximum alone opens nothing** — the boundary that
[[problems/planner-cash-with-no-road-stopped-the-plan]] met.

## Consequences

- In the prototype, 135 of 135 plans passed the step counter (S1: 6 of 11), and the best G5 plan did not get worse: the
  rule removes only equivalent ways to move cash, given one spread per scenario, free transfers and a direct rate for
  each pair.
- **The rule alone made the proof worse**: with the cents still inside SCIP, the two runs of 20 that closed closed on
  false values (tens of euros above the true optimum). The rule therefore shipped together with continuous money and a
  reserve per posting — [[decisions/planner-continuous-money-reserve-and-wide-model]].
- **The PAC has no cash rule.** Its routes are declared by the user, one decision per route, each with a cap; `pool_cells`
  is empty for it, also after SLIP ([[decisions/pac-on-the-common-planner-engine]]). Its «no back and forth» is a
  separate row, C3 (SLIP-A3): of two opposite lanes the model keeps one (SOS1 on the amounts, `constraints/funding.py`),
  and the replay refuses both used together (`dd74ebb7b`, `92cf1cd20`).
- A lesson of the same diagnosis (lot S1): squared as one long sum, the distance row was expanded into pairwise
  products of integer variables, and cuts on them deduced a false bound at node 1 (the code's docstring says SCIP
  expanded it; the consultant's check of 16/11 found PySCIPOpt's `Expr.__pow__` doing it). The cure in the code: one
  variable per residual with an epigraph for its square (`objectives.py`), and `expr/pow/expandmaxexponent = 1` in both
  Tools (`solver.py`), for when presolve aggregates that variable away.

## Source files

| Role | Path |
|------|------|
| Cash rule, `pool_net`, `derive_transfer_quanta` | `backend/app/services/pac_allocator/constraints/pool.py` |
| C3, opposite lanes in the PAC | `backend/app/services/pac_allocator/constraints/funding.py` |
| Conversions towards cash cells | `backend/app/services/pac_allocator/evaluation/reachability.py` |
| Step counter, `assert_executable` | `backend/app/services/pac_allocator/plan_sequence.py` |
| Epigraph, SCIP settings | `backend/app/services/pac_allocator/objectives.py`, `backend/app/services/pac_allocator/solver.py` |
| Cash rule tests | `backend/test_scripts/test_services/test_pac_planner_cash_rule.py` |
| Cash rule note | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/notes/regola-cassa-eseguibilita.md` |
| Specification §16.1–16.5 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/specifica-REB.md` |
