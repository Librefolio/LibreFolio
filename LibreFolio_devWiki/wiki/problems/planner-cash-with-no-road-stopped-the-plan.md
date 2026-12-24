---
title: "Planner: cash that no buy can reach stopped the plan — a row with no variable, and accounts that never let that cash lose value"
category: problem
status: resolved
date: 2026-12-02
tags: [backend, pac-allocator, rebalancer, planner, scip, cash, reachability, accounting, limits, release-1.4, project-67]
related:
  - features/F-107
  - features/F-108
  - decisions/pac-on-the-common-planner-engine
  - decisions/rebalancer-cash-rule-one-balance-per-cell
  - decisions/planner-limits-on-target-entries
  - sources/project67-rebalancer-ingest-2026-12
---

# Problem: cash with no road to a purchase stopped the plan

## Symptom
After SLIP moved the PAC onto the common engine (A2b, `bcfe51665`, 02/12/2026), the PAC lets the user select a Broker's
cash that has **no road** to any purchase: no buy route on that Broker, no declared funding route out of it. Nine hand
drafts (a Broker with 2 000 € that cannot be invested; targets 30/30/40 %; 0–100 € of contribution) showed it: five
ended in an engine error, one was refused at the entry check («the minimums exceed the base»), and three published
a «Not invested» row a few cents wrong. A Rebalancer with nothing to buy and two cash targets also failed inside SCIP.
The developer's reaction: «mi fa pensare che i vincoli siano scritti male».

## Root Cause
Three separate defects, and one choice that is not a defect (consultant's re-reading, 02/12/2026):

1. **A cash row with no variable.** A selected cash cell that no buy, transfer or conversion touches has a constant
   balance; `addCons` on a constant raised an `AssertionError` (`constraints/cells.py`, and the same for the pin of a
   constant stage in `solver.py`). No limit was needed: a selected cash cell that no decision touches was enough.
2. **The accounts assumed that cash never loses value.** Since A2b that cash can be converted (towards a cash entry with a
   minimum) and pay a spread. `free_cash` subtracted `trapped_funding` at its **starting** value, so the spread came out of
   the contribution's free cash. Example: 52.50 € of contribution, one share at 52.40 €, 40.22 € converted on the
   no-road Broker: 0.10 € left free, minus 0.20 € of spread → −0.10 €, and the result schema refused the plan.
3. **The minimums check was stricter than reality.** It did not count no-road cash that a conversion on the same
   Broker can bring into the cell — against its own rule: «a check before the calculation must never be stricter than
   reality».
4. **Not a defect: the base of the PAC's targets** is the money with a road to a purchase, `R = fixed_reference`
   ([[decisions/pac-on-the-common-planner-engine]]). Putting all selected cash in the base was measured: with 2 000 €
   that cannot be invested and a 100 € contribution, «Not invested» reads 2 047.60 €, 97.5 % of the base, and on one draft the mix changes
   (1, 1 and 7 shares → 0, 1 and 12) because unreachable money inflates every target.

## Solution
The developer kept the base (02/12/2026, evening): «la UI attuale già permette di scegliere la liquidità dei broker che
si vuole usare; se un utente non vuole usare quella liquidità, è giusto che possa non farlo». One lot, train 10
(`711d149ab` … `a5b00f629`):

- **A row with no decision is decided as a constant** (`711d149ab`, `cells._add_nonnegative_row`): true needs no row;
  false makes the model infeasible by name.
- **No-road cash is counted at its final value** (`718f232c6`, `evaluation/economics.py`). What it loses on the way —
  its own conversion's spread and rounding — is a cost of the plan, published as **`trapped_loss`** (`f8a9cccba`):
  `trapped_loss = max(0, trapped_funding − V)`, where `V` is the final value of the no-road cells plus the no-road
  contributions. In a cell partly reachable (a route with a cap) **the base pays first**: the no-road part is the last to
  lose. The identity becomes `uninvested = free + reserves + losses + rounding − trapped_loss`; the schema holds
  `0 ≤ trapped_loss ≤ trapped_funding`, and the accounts also require `trapped_loss ≤ F − W`.
- **The minimums check counts** no-road cash of the same Broker that a conversion can reach (`2c7f5308e`,
  `limits.check_minimums_exceed_reference`, `limits.trapped_cash_by_cell`).
- In the PAC the allocation table's «Costs of the base» is `F − W − trapped_loss`, what the base lost; the Rebalancer
  keeps `F − W`. The «Costs and fees» tile stays `F − W` in both Tools.
- *Since contract `2.1.0` (1.5) `trapped_loss` and the other terms of the identity are no longer published, because no
  screen read them: the engine keeps them in its exact evaluation (`models/outcome.py`), and the result schema derives
  the lost part back from the published lines to check it
  ([[decisions/planner-compact-exposures-and-size-limits]]).*
- *Also since 1.5, cash with no road beside a cash entry that has a **weight** is refused at the entry
  ([[decisions/pac-cash-as-a-target]]).*

## Prevention
- The nine drafts are a test (`test_cash_with_no_road_pays_its_own_conversion`), with the large-contribution drafts
  (same shares bought as before), «a maximum alone on no-road cash is proven unsatisfiable», and «no-road cash with no
  limit is left alone».
- **A maximum alone opens no conversion** (`reachability.fx_decision_specs` opens one only towards a cash cell with a
  weight or a minimum): such a draft answers «no plan with these limits», proven.
- When an accounting identity carries a quantity at its starting value, ask whether the plan can now change that value.

## Source files

| Role | Path |
|------|------|
| Constant row | `backend/app/services/pac_allocator/constraints/cells.py`, `backend/app/services/pac_allocator/solver.py` |
| `trapped_loss`, final value of no-road cash | `backend/app/services/pac_allocator/evaluation/economics.py` |
| Who has a road | `backend/app/services/pac_allocator/evaluation/reachability.py` |
| Minimums check | `backend/app/services/pac_allocator/limits.py` |
| Result identity and bounds | `backend/app/schemas/pac_allocator/results.py`, `backend/app/services/pac_allocator/models/outcome.py` |
| Uninvested row | `backend/app/services/pac_allocator/rebalancer_report.py` |
| Tests | `backend/test_scripts/test_services/test_pac_planner_slip.py` |
| Consultant's re-reading and the form | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` («Cassa senza strada») |
