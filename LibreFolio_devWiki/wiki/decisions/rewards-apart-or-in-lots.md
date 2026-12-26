---
title: "Rewards apart or in lots: a merged view of the lots, never a data model"
category: decision
status: resolved
date: 2026-11-24
tags: [lots, reward, staking, fifo, lifo, lots-analysis, view, project-79, release-1.4]
related:
  - decisions/reward-income-in-kind
  - decisions/lots-fifo-and-lifo-one-request
  - concepts/d1-income-eligibility-window
  - entities/fifo-lot-engine
  - entities/lots-analysis-service
  - decisions/fifo-runtime-decision
  - sources/release14-rewards-lifo-global-view-2026-11
---

# Decision: the rewards spread over the lots are a view of the lots panel

## Context

The user of issue #90 asked for rewards «spread over the existing lots». The tax study showed that merging is right
only as a **view** in pool or average-cost systems (UK, Italy's managed regime, France), and wrong as the data model:
it deletes the reward's date (holding periods in Germany and the US, the Italian LIFO) and its value on receipt (the
income almost everyone taxes). The data model stays the dated lot at value ([[decisions/reward-income-in-kind]]).
The developer proposed on 23/11/2026 a selector, like FIFO/LIFO: since the lots are computed at runtime
([[decisions/fifo-runtime-decision]]), a merged view can always be derived from the saved rows, and the reverse is
impossible.

## Decision

A request parameter of the lots analysis, `reward_allocation: OWN_LOT | MERGED` (`RewardAllocation` in
`financial_math/fifo/models.py`), default `OWN_LOT`. Nothing is saved. The rest of the app (Dashboard, NAV, returns,
AI Export) always uses `OWN_LOT`.

- **OWN_LOT, «Rewards apart»**: each reward is a lot of its own at its value on receipt; its income goes to the lots
  held at D-1, or to its own lot.
- **MERGED, «Rewards in lots»**: the units join the lots the broker held at the close of D-1, at no cost and with no
  date of their own, like a partial split: the lots' cost stays, their unit cost falls. **No income is booked** for
  them in this view, or the total would count the value twice.

The merge rules, settled with the consultant (S3-Q1…Q4, 24/11/2026) and implemented in `_apply_reward_merge`
(`2fb54c46a`):

- **Per broker**: only the LONG lots of the reward's broker.
- **First of its day.** The event `REWARD_MERGE` has phase 3 in `_EVENT_PHASES`, after transfers (0, 1) and splits
  (2), before the inflows (4) and the outflows (5). It merges into the lots **held at the close of D-1** — the same
  window as the income ([[concepts/d1-income-eligibility-window]]): a lot bought that day has not earned the reward.
  A split on the same day runs first, so the merge sees the post-split quantity; a sale on the same day finds the
  merged units.
- **In custody only**: units in transit at D-1 take no share.
- **Pro rata to the open quantity**, each share cut to 10 decimals (`_QUANTITY_QUANTUM = 1e-10`, the database
  precision; *since 1.5* at the 15th significant digit of the largest quantity the shares make,
  [[decisions/numbers-limited-by-significant-digits]]); the remainder goes to the lot with **the most open units** (the oldest on a tie), so the shares add up to
  the reward exactly. Inside a lot, the share is spread over its fragments at the broker the same way.
- **No lot held at D-1** (even with a BUY that day): the reward keeps a lot of its own **at cost 0**, and the
  informational issue `REWARD_NOT_MERGED_NO_OPEN_LOT` says so. It is in `_INFORMATIONAL_CODES`: the analysis stays
  `COMPLETE`.
- The average-cost lines of the panel follow the view: `_rewards_at_no_cost()` (`lots_analysis_service.py`) hands them
  every REWARD at cost 0 in MERGED.
- Each merge is recorded as a `RewardMerge` row (lot, units added, `ratio`), shown as `LotTimelineEventKind.REWARD_MERGE`
  on the lot.

**Total value and total return are the same in both views**; only the split between income and price gain, and the
cost and gain of single lots and sales, change.

### The golden figures (plan §5, tests)

Lot A 500 units at 0.30 (2024), lot B 500 at 0.60 (2025), one reward of 20 units worth 10 (0.50 a unit) on 01/03/2026,
then sales at 0.70:

| Case | Expected |
|---|---|
| Sell 20, OWN_LOT, FIFO | gain 8.00 (from A), income 10 |
| Sell 20, OWN_LOT, LIFO | gain 4.00 (the reward's lot, the newest), income 10 |
| Sell 20, MERGED, FIFO | gain ≈ 8.12 (A′ 510 at 150/510), no income |
| Sell 20, MERGED, LIFO | gain ≈ 2.24 (B′ 510 at 300/510), no income |
| Sell all 1 020 | OWN_LOT 254 realized + 10 income; MERGED 264 realized. **264 in both** |

## The selector

The panel shows «Where the rewards go» (`LotsAnalysisPanel.svelte`) only when the scope holds a reward — read from the
first answer's lot events (`REWARD`, `REWARD_MERGE`) and income events — or while MERGED is on, so the user can always
go back. MERGED is a request of its own; changing FIFO/LIFO while it is on recomputes the merged view; a new scope
starts again at OWN_LOT. The names «Rewards apart» / «Rewards in lots» were the developer's (P-27); it started as a
switch («Spread rewards across lots») and became a two-button selector in STK-3b (`94eb9c185`). The reward lots group
of the Lots table follows the same rule in both views: in MERGED only the rewards that found no lot remain lots of their
own, so only those can be grouped (`rewardLotGroups.ts`).

## Rejected

- **Merged as the stored model** (the user's proposal): loses date and value for good.
- **The merge after the day's purchases** (the STK-3 worker's proposal, so a same-day BUY would get its share):
  changed by the consultant on 24/11 — a lot bought on D has not earned the reward, and both views must split a reward
  over the same lots as its income.
- **Counting units in transit**: they are not at the broker.

## Source files

| Role | Path |
|------|------|
| Enum and merge row | `backend/app/services/financial_math/fifo/models.py` |
| Merge in the engine | `backend/app/services/financial_math/fifo/engine.py` |
| Request field and response metadata | `backend/app/schemas/portfolio/lots.py` |
| Service (income only in OWN_LOT, WAC at no cost in MERGED) | `backend/app/services/portfolio/lots_analysis_service.py` |
| Panel selector | `frontend/src/lib/features/brokers/lots/LotsAnalysisPanel.svelte`, `frontend/src/lib/features/brokers/lots/LotsAnalysisPanel.rewardAllocation.test.ts` |
| Engine tests | `backend/test_scripts/test_services/test_financial/test_fifo_reward_merged.py`, `backend/test_scripts/test_services/test_financial/test_fifo_reward.py` |
| Theory page | `mkdocs_src/docs/financial-theory/instruments/transaction-types/reward.en.md` |
| Plan (§4, §5, STK-3 answers) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/plan-phase02StakingRewards.prompt.md` |
