---
title: "Lots: a linked charge skips the ladder and lands on its parent's lots (step 0)"
category: decision
status: resolved
date: 2026-11-20
tags: [lots, fifo, fee, tax, linked-charges, financial-math, data-quality, issue-25]
related: [decisions/linked-charges-child-to-parent, concepts/deterministic-cost-matching-ladder, decisions/fifo-v4-cost-allocation-ladder, concepts/d1-income-eligibility-window, concepts/asset-orphan-vs-portfolio-level-cost, entities/fifo-lot-engine, entities/lots-analysis-service, sources/project66-linked-charges-2026-11]
---

# Decision: a linked charge goes to its parent's lots, before the ladder

## Context

Before 1.4 the lots engine never knew which trade a FEE or a TAX belonged to. It pooled the charges of one broker,
day and currency and spread the pool with a deterministic ladder (same-day trades, previous day, holdings, orphan:
[[concepts/deterministic-cost-matching-ladder]]). With the link of project 66
([[decisions/linked-charges-child-to-parent]]) the user, or an importer, says it. The question was what the engine
does with that certainty, and with the edge cases the ladder never had: a parent outside the analysed range, a
parent that is an income, an income of amount 0.

## Options considered

1. **The behaviour before 1.4: the ladder for every charge.** A tax booked days after a sale fell on the lots still
   open that day, or stayed orphan, although the link now says which sale it is. The plan (approved 16/11) took the
   link into the lots from the start: its objective says the lots charge a linked cost to the right trade without
   estimating.
2. **Step 0 before the pools (chosen, M1, 20/11/2026).** A charge linked to a BUY or SELL the engine replayed leaves
   the pool and goes, alone, to the lots that trade opened and closed, **whatever its date** (rule `LINKED_TRADE`,
   its own audit group dated on the charge). Every other charge follows the ladder unchanged.
3. **A parent after the end of the analysis → back to the ladder** (the plan's first text). An independent
   financial-math review of M1 showed the trap: a 5 € fee dated 10/03 and linked to a buy of 12/03 lands on lot A
   (open since January) in an analysis ending 11/03, and on lot B from 12/03 on. The same charge moves between lots
   as the window moves.
4. **That parent → the charge stays orphan until the analysis reaches the parent (chosen, M1b).** Proposed by the
   reviewer, decided by the developer through the coordinator on 20/11 («lasciarla orfana finché non arrivano i nuovi
   dati»).

For an income parent (D12, proposed by the consultant on 16/11, standing unless vetoed):

- **A (chosen, M2):** split among the lots that earned that income, by units held on the day before (the D-1 rule of
  the income itself, [[concepts/d1-income-eligibility-window]]), rule `LINKED_INCOME`. If the income is orphan, the
  charge is orphan with it — the rule a TAX on an income already had.
- B: link only, the ladder keeps the day's lots. Rejected: it ignores what the user stated.

## Decision

`_allocate_linked_charges` in `financial_math/fifo/engine.py` runs first inside `_allocate_cost_pools`. For each
FEE/TAX event, in this order:

| Case | Outcome |
|---|---|
| Parent is a BUY/SELL or a DIVIDEND/INTEREST of the charge's broker dated **after** `replay_until` | Orphan, empty group (`LINKED_TRADE` or `LINKED_INCOME` by the parent's kind), issue `ASSET_COST_LINKED_PARENT_AFTER_RANGE` (WARNING) |
| Parent is a trade the engine replayed | The trade's lots (`_split_trade_cost`), `LINKED_TRADE` |
| Parent is an income (the engine's event, or only its facts when the amount is 0, M2b) | The lots held on the income's D-1, `LINKED_INCOME`; none → orphan with `ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS` |
| Parent is a REWARD the engine replayed (*since 1.5*) | Where the reward's income goes, by the same weights (`LINKED_INCOME`): the lots held the day before; its own lot if there is none or the reward is kept apart; in the merged view the lots that took its units |
| Unlinked, or a parent the engine neither replays nor knows the facts of | The ladder, unchanged |

Linked groups are sorted by charge date, then id. A linked charge leaves the pool **before** the pool is formed,
so it can never be counted twice (allocated + orphan = total stays the conservation test).

**The parent's facts come from one extra read.** `LotsAnalysisService._load_linked_parents` reads date, type and
broker of every parent, **with no date filter and no amount filter**, kept to the asset and the scope. Without it the
engine could not tell «after the range» from «unknown», and an income of 0 — which `_load_income_transactions` leaves
out — would have no facts. A parent outside asset or scope has no facts, so its charge takes the ladder (a defence
only: the link already requires the same broker and asset).

**Zero income (M2b).** The API accepts a DIVIDEND or INTEREST of 0 (the cash rule skips zero), so a tax linked to it
is a real case. The consultant chose (b): the charge follows the lots of the income's D-1, as M2. Refusing a zero
income on input was rejected: a new 422 outside the project, and a zero income with its tax can be intended.

## Consequences

- Only the **net** figures of the lots move. Cost basis, average price and gross P&L do not: a linked charge goes
  into `allocated_fees` / `allocated_taxes`, never into the cost (decision D3, see
  [[decisions/linked-charges-child-to-parent]]).
- A charge linked to a DEPOSIT or WITHDRAWAL has no asset and never reaches the engine; it stays a broker-level cost
  ([[concepts/asset-orphan-vs-portfolio-level-cost]]).
- With no `date_to` the end is today: a charge linked to a trade dated in the future waits, and the lot analysis is
  DEGRADED until that day (noted by the lane in M1b).
- AI Export needed no change (M3): it reads only lot status, `failure_codes` and `allocated_fees`/`allocated_taxes`,
  so a linked charge is already on the right lot. Guards in `test_ai_export_linked_charges.py`.
- `AllocationRuleLiteral` in the API schema gained the two rules in M1 (not M3 as planned): without the rule's name
  the response would fail validation.
- The plan said «one module reads and writes the link» (`charges.py`). True for writes and rules; this read
  (`_load_linked_parents`) and the promote suggestions (`promotion.py`) read the column directly. No rule is copied.

## Links

- [[decisions/linked-charges-child-to-parent]] — the link itself
- [[decisions/fifo-v4-cost-allocation-ladder]] — the ladder that now runs after step 0
- [[entities/fifo-lot-engine]], [[entities/lots-analysis-service]]
- [[sources/project66-linked-charges-2026-11]]
- Commits: `caeebf709` (M1), `b8d3d43aa` + `e0d09a837` (M1b), `714b8fb44` + `050c6e2de` (M2), `deee90d87` (M2b)

## Source files

| Role | Path |
|------|------|
| Step 0, waiting and orphan groups | `backend/app/services/financial_math/fifo/engine.py` |
| `LinkedParent` on the event | `backend/app/services/financial_math/fifo/models.py` |
| The parents' facts (`_load_linked_parents`) | `backend/app/services/portfolio/lots_analysis_service.py` |
| `LINKED_TRADE`, `LINKED_INCOME` in the API | `backend/app/schemas/portfolio/lots.py` |
| The two issue codes | `backend/app/schemas/portfolio/data_quality.py` |
| AI Export guard | `backend/test_scripts/test_services/test_ai_export_linked_charges.py` |
| Developer manual | `mkdocs_src/docs/developer/backend/transactions/fifo_lot_engine/economic-allocation.md` |
