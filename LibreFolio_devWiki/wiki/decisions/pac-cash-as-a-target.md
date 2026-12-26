---
title: "PAC allocator: a Broker's cash can be a target — the plan's money widens to include it, and a cash weight the plan cannot respect is refused before the search"
category: decision
status: resolved
date: 2026-12-22
tags: [backend, frontend, pac-allocator, planner, cash, targets, reachability, validation, release-1.5]
related:
  - features/F-107
  - decisions/pac-on-the-common-planner-engine
  - decisions/planner-limits-on-target-entries
  - decisions/planner-one-score-objective
  - problems/planner-cash-with-no-road-stopped-the-plan
  - sources/release-1.5-planner-2026-12
---

# Decision: «keep 10 % in cash» as a weight of the PAC

## Context

Until 1.4 the PAC let a cash entry (one Broker, one currency) carry a minimum and a maximum, but no weight: the Rebalancer
could aim at «10 % in cash», the PAC could not. The two Tools share one engine, so the model was ready. The open question
was what the percentages are a share of.

## Options Considered

- **Keep the reference as it was**, the money that can reach a **purchase**. Example with invented figures: 900 € go to the
  Broker of the ETF, 100 € to a savings account, and the user asks for 90 % ETF and 10 % cash. Only 900 € count, so the
  plan buys 810 €, sends 90 € to the savings account, and 100 € stay unused.
- **Count also the money that can reach a cash with a weight** — chosen by the developer on 22/12/2026, who changed the
  rule they had given on 02/12. The same example gives 900 € of ETF and 100 € of cash.
- **Accept any cash weight and let the search do its best**: refused for two cases, below.

## Decision

- The weights of Assets and cash entries add up to 100 %. A weight is a share of **the plan's money**, not of the user's
  wealth: 1 000 € at 60/30/10 gives 600 €, 300 € and 100 € left in cash. «10 % of everything I own in cash» is a question
  for the Rebalancer.
- **`R`, the reference of the PAC, is the money that can reach a purchase or a cash with a weight.** Without cash weights
  nothing changes.
- **Two cash weights are refused before the calculation**, each with its code (`limits.check_weighted_cash`):

| Code | When | What the engine would do without the check |
|---|---|---|
| `pac_allocator.cash_weight_trapped` | next to that cash lies money that no road takes to a purchase, and at least one Asset has a weight | the cash goes over its share, and the plan buys less to make up for it |
| `pac_allocator.cash_weight_unreachable` | no selected money can arrive in that cash | the cash stays under its share, and the plan buys more to make up for it |

  The two refusals exist because the score squares every gap: a gap the plan cannot close pushes the others in the wrong
  direction. An answer that looks precise would be wrong.
- **The exposures** (type, sector, country) stay on the invested value: with 60/30/10 their targets are 66.7 % and 33.3 %.
- With the whole weight on cash the plan deposits, buys nothing, and shows no exposure.

## Consequences

- `pac_allocator.cash_weight_unsupported` is gone from the API, a breaking change listed in the CHANGELOG.
- In a PAC result, a cash entry with a weight has the same row as in the Rebalancer (today, target, after).
- **What the check does not cover**, on purpose: 1 000 € that can go only to an ETF and 300 € that can go only to a cash at
  10 % leave part of the 300 € unused. It behaves like an ETF stopped by a cap, and the table shows the gap.
- An external account cannot receive deposits, so a weight on its cash has its own text in the page.

## Source files

| Role | Path |
|------|------|
| The two checks | `backend/app/services/pac_allocator/limits.py` |
| Who can reach what | `backend/app/services/pac_allocator/evaluation/reachability.py` |
| Reference `R` | `backend/app/services/pac_allocator/evaluation/economics.py` |
| Cash rows of a PAC result | `backend/app/services/pac_allocator/rebalancer_report.py` |
| Issue codes | `backend/app/schemas/pac_allocator/base.py`, `backend/app/services/pac_allocator/issues.py` |
| Targets step | `frontend/src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.svelte` |
| Tests | `backend/test_scripts/test_services/test_pac_planner_pac_cash.py`, `frontend/src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.cash.test.ts` |
| Developer page (edge cases) | `mkdocs_src/docs/developer/backend/pac_allocator/edge_cases_and_tests.md` |
| User page | `mkdocs_src/docs/user/tools/pac-allocator/routing-targets.en.md` |
| Plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/01_planner/plan-phase1.5Planner.prompt.md` |
