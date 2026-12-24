---
title: "Project 67 — Portfolio Rebalancer and PAC allocator, full ingest (release 1.4): cash, rounding, limits, proof, search time, the broker profile, SLIP"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/
tags: [pac-allocator, rebalancer, planner, scip, tools, brokers, release-1.4, project-67]
related:
  - sources/project67-rebalancer-2026-11
  - features/F-108
  - features/F-107
  - decisions/rebalancer-cash-rule-one-balance-per-cell
  - decisions/planner-continuous-money-reserve-and-wide-model
  - problems/planner-cash-with-no-road-stopped-the-plan
  - decisions/planner-limits-on-target-entries
  - decisions/planner-proof-labels-local-optimum-margin
  - problems/planner-proven-plan-read-as-time-limit
  - decisions/planner-search-time-turns-by-usable-cpus
  - decisions/pac-on-the-common-planner-engine
  - decisions/broker-operating-profile-json-document
---

# Source: project 67, full ingest

## Summary
The filing of 04/12/2026 ([[sources/project67-rebalancer-2026-11]]) recorded the single score and the same-plan question.
This ingest reads the rest of the folder `Release_2/Phase_1.4/67_rebalancer/` — `decisioni-REB.md` (§1, §7, §13, §14),
`specifica-REB.md` §16 (the cash rule, the cents outside the solver, the two models, the three runs, the margin, the
turns), the block plans for the broker profile, the search time and SLIP with their «Andamento» — and the consultant's
lane notes (`REB-*`: cash rule, cash with no road, the reserve, the margin, the size table, the turns window, the
tie-break wait, the closing). Code claims were checked on `dev_release2` at `b807ad21c`; where a note and the code
disagree, the pages say what was delivered. Measurements (the 198-request battery, the size table, the prototypes) are
the lane's and the consultant's, on synthetic requests, not re-run.

What 1.4 delivers for the two planner Tools, beyond the score: a cash rule that makes every Rebalancer plan executable;
continuous money in SCIP with a one-minor-unit reserve per rounded posting and a wide model for tight cash bands; limits
on every entry; a proof badge with a margin; three searches timed by usable CPUs, with streamed phases; the broker's
operating profile; and the PAC on the same engine (SLIP). «Invest and sell» and «pause and resume» are not
delivered in 1.4: they come with 1.5 ([[sources/release-1.5-planner-2026-12]]).

## Key Takeaways
- **Converted money never travels** (R1, R2): one signed balance per cell, so transfers, then conversions, then
  purchases always pay — [[decisions/rebalancer-cash-rule-one-balance-per-cell]].
- **Money is continuous in SCIP**, shares stay whole; each rounded posting keeps one minor unit back. Removing the reserve
  was measured (11 → 0 plans on 24 tight requests) and reversed by the developer on 02/12: «devono essere uniformi» —
  [[decisions/planner-continuous-money-reserve-and-wide-model]].
- **Cash with no road to a purchase** pays only its own conversion (`trapped_loss`) and no longer stops the plan; the
  PAC's base stays the reachable money — [[problems/planner-cash-with-no-road-stopped-the-plan]].
- **«Required purchase» is gone**: without it doing nothing is always feasible, so an infeasible model with limits names
  the limits; three checks before the calculation, never stricter than reality —
  [[decisions/planner-limits-on-target-entries]].
- **«Local optimum (within X)»**: the second-highest usable bound of three runs; a numerical error is a note —
  [[decisions/planner-proof-labels-local-optimum-margin]].
- **A tie-break's empty face is a tolerance fact, not a verdict**: two repairs ended a false «time limit reached» —
  [[problems/planner-proven-plan-read-as-time-limit]].
- **30 s per search, in turns below three CPUs**: 65/100/135 s waiting limits, phases streamed, `proxy_read_timeout 150s`
  — [[decisions/planner-search-time-turns-by-usable-cpus]].
- **The broker profile is one strict JSON document**, copied into a plan and merged back on request —
  [[decisions/broker-operating-profile-json-document]].
- **The PAC is the Rebalancer without positions, with declared routes and `R = fixed_reference`** —
  [[decisions/pac-on-the-common-planner-engine]].

## Smaller facts, checked on the code
- **Exposures** (`bd548e037`, developer's decision of 13/11): the Rebalancer's exposures by type, sector and country are on
  the whole portfolio, cash included, with one `cash` row always present; before on `F`, after on `W` (plus any rounding
  top-up), target from the entries' weights (`rebalancer_report.build_rebalancer_exposure_rows`). The PAC's result uses
  the same layout since SLIP-D.
- **Today's figures while editing** (B4, `3656d4ac5`): both services answer `operation="preview"` — the normalizer and one
  exact replay, no SCIP, the platform's short deadlines, `deterministic=True` — with the total, each row's weight today,
  the three fidelity `λ` and the limit checks.
- **«Copy the request»** (R1-B, `da5646031`): on a failed calculation the error panel copies the request it sent, amounts
  included, to the clipboard for a report; nothing is kept on the server (`planner/result/ToolErrorPanel.svelte`).
  The engine's log names only the message classes in `MESSAGE_SAFE_ERRORS`, whose messages carry no amount.
- **TL-9** (developer, 24/11; delivered 04/12): the rows of «Maximum acceptable cost» are round figures on a scale —
  reference = base unit × 10^x nearest to 5 % of the total, rows at 1/5, 1/2, 1 and 2 times it
  (`planner/acceptableCost.ts`). The consultant's closing note (04/12, morning) still calls it not started.

## Traced only in part
- «Sectors partly unknown count as Other» (CHANGELOG, Changed, 18/11): the planner source drops a whole sector
  distribution only when a key is not a known sector (`source/classifications._parse_saved_distribution`), and «Other» is
  a known one (`FinancialSector.OTHER`). The gallery commit `ed65380da` says why the result changed: since lane 68's D4
  the PAC reads normalised sector maps from the asset profile, so a split with an unknown part reads Technology plus
  Other instead of Uncategorised. The normalisation itself was not traced here.

## Open after 1.4
Sales and taxes (F3b, C1, C2); «pause and resume» (PAUSA-1/2/3, start of 1.5); a cash entry with a weight in the PAC; the
PAC's countries coloured by weight; three «Balanced» and 61 «Target first» requests of the battery not proven; the
three-Broker round and two other absurd plans removed only by the tie-break «fewer operations».

## Wiki Pages Created
- [[decisions/rebalancer-cash-rule-one-balance-per-cell]]
- [[decisions/planner-continuous-money-reserve-and-wide-model]]
- [[problems/planner-cash-with-no-road-stopped-the-plan]]
- [[decisions/planner-limits-on-target-entries]]
- [[decisions/planner-proof-labels-local-optimum-margin]]
- [[problems/planner-proven-plan-read-as-time-limit]]
- [[decisions/planner-search-time-turns-by-usable-cpus]]
- [[decisions/pac-on-the-common-planner-engine]]
- [[decisions/broker-operating-profile-json-document]]

## Source files

| Role | Path |
|------|------|
| Decisions | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/decisioni-REB.md` |
| Specification §16 | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/specifica-REB.md` |
| Cash rule note | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/notes/regola-cassa-eseguibilita.md` |
| Broker profile | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step4BrokerProfile.prompt.md` |
| Search time | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step7SearchTime.prompt.md` |
| SLIP | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/67_rebalancer/plan-phase02Step8Slip.prompt.md` |
| Engine | `backend/app/services/pac_allocator/planner.py`, `backend/app/services/pac_allocator/proof.py`, `backend/app/services/pac_allocator/seed_runs.py` |
| Exposures and shared rows | `backend/app/services/pac_allocator/rebalancer_report.py` |
| Preview | `backend/app/services/pac_allocator/preview.py` |
| Error panel | `frontend/src/lib/features/tools/pac-allocator/planner/result/ToolErrorPanel.svelte` |
| Cost table rows | `frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts` |
| Engine developer pages | `mkdocs_src/docs/developer/backend/pac_allocator/index.md`, `mkdocs_src/docs/developer/backend/pac_allocator/solving.md` |
