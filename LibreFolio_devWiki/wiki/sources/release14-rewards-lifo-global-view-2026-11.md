---
title: "Projects 79, 69 and 74 — Rewards in kind, lots in LIFO, the Dashboard's Global view (release 1.4)"
category: source
source_type: plan
date_ingested: 2026-12-10
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/
tags: [reward, staking, lots, fifo, lifo, dashboard, aggregation, release-1.4, project-79, project-69, project-74]
related:
  - decisions/reward-income-in-kind
  - decisions/rewards-apart-or-in-lots
  - decisions/lots-fifo-and-lifo-one-request
  - decisions/dashboard-global-view-sum-of-brokers
  - problems/same-day-income-counted-as-new-capital
  - features/F-081
  - entities/fifo-lot-engine
  - entities/lots-analysis-service
---

# Source: rewards in kind, LIFO lots and the Global positions view (1.4)

## Summary

Three project folders of the release 1.4 journal (`Release_2/Phase_1.4/`), with their lane checkpoints:

- **`79_stakingRewards/`** (issue #90, 22–26/11/2026): the tax study (`analisi-fiscale-STK.md`), the design plan
  (approved 23/11), the explanation of STK1-1 for the developer and the per-lot status files. Lots STK-1…STK-6 were
  delivered on 23–24/11 (STK-7, a plugin for the user's own platform, waits for a real export). Lane 86 refined the
  reward lots UI on 25/11.
- **`69_lotsLifo/`** (approved 11/11, delivered 12/11/2026): the analysis with the legal study (Italy and five other
  systems), the questions D1–D12, the plan L1–L5 and the consultant's opinion on L3.
- **`74_dashboardAggregate/`** (issue #80, 16/11/2026): the plan, the mockup and the layout checkpoints of the
  «Global / Broker» selector; delivered the same day, L1–L8.

## Key Takeaways

- A **REWARD** is a dividend reinvested the same day with no cash: a dated lot at its value on receipt, that value
  also income; one function, `financial_math/income.py`, says what any transaction earns —
  [[decisions/reward-income-in-kind]].
- The «spread over the lots» the user asked for is a **view** of the lots panel (`reward_allocation=MERGED`), never the
  model: merging loses date and value, the dated lot can always be merged later — [[decisions/rewards-apart-or-in-lots]].
- **FIFO and LIFO** come from one engine and one queue function; one load, one replay per method, one response with
  `methods`; inflows before outflows inside a day — [[decisions/lots-fifo-and-lifo-one-request]].
- A transferred lot keeps its purchase date with every broker in scope, and is born on arrival when the scope is the
  receiving broker alone; ordering by arrival was rejected after the legal study (D10).
- The Dashboard's **Global** row is the sum of the brokers, with ratios of sums; a sale keeps the selling broker's
  cost; every Global row has `broker_id` null — [[decisions/dashboard-global-view-sum-of-brokers]].
- Comparing a REWARD with DIVIDEND + BUY exposed a defect of the K/R split, fixed in 1.4 —
  [[problems/same-day-income-counted-as-new-capital]].

## What the code confirms (10/12/2026, `b807ad21c`)

- `RewardAllocation`, `LotMatchingMethod`, `_EVENT_PHASES` with REWARD in phase 4 and REWARD_MERGE in phase 3 (the plan
  said phase 3 for REWARD before STK-3 moved the phases).
- `doc_slug` of REWARD is `"reward"` (STK-2a had it None until the theory page landed in STK-6).
- `POST /assets/prices/reward-values` reads the close of the very day; `_EQUIVALENT_TYPES` in `brim/duplicates.py`.
- REWARD mapping in Coinbase, Crypto.com, Freetrade, Bitvavo, CoinTracking, the Generic CSV, and later Revolut X
  (01/12, outside project 79).
- `asset_groups.py`, `group_by` in the report query and in the report's cache key, `broker_ids` on the rows.

## CHANGELOG lines this group covers (1.4)

✨ Added «Rewards in kind» (the type, the form's value, the selector «Where the rewards go», the reward lots group,
the theory page, AI Export income), «Fill reward values from price history», «Lots analysis in FIFO and LIFO», the
Positions «Global or Broker» line, `POST /portfolio/report` `group_by`; 🔄 Changed: rewards from imports, the Income row
of the Period P&L card, lots analysis inflows before outflows in a day; 🐛 Fixed: Bitvavo staking, the dividend spent on
a purchase the same day; ⚠️ Breaking: the response of `POST /api/v1/portfolio/lots/analysis` (`methods.FIFO` /
`methods.LIFO`, `matching_methods`).

## Not verified on the code

- The legal readings (Italian articles, the German, US, French, Spanish and UK rules) come from the journal's study,
  with its own confidence marks; they are documentation, not code.
- The UK note on Freetrade free shares (cost = market value on receipt for CGT) was marked uncertain as income.

## Source files

| Role | Path |
|------|------|
| Rewards plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/plan-phase02StakingRewards.prompt.md` |
| Tax study | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/analisi-fiscale-STK.md` |
| STK1-1 explanation | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/spiegazione-STK1-1-dividendo-reinvestito.md` |
| STK-3 status | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/79_stakingRewards/stato-79-STK3.md` |
| LIFO plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/69_lotsLifo/plan-phase02LotsLifo.prompt.md` |
| LIFO analysis and questions | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/69_lotsLifo/analisi-LIFO.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/69_lotsLifo/domande-LIFO.md` |
| Global view plan | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/74_dashboardAggregate/plan-phase02DashboardAggregate.prompt.md` |
| Code | `backend/app/services/financial_math/income.py`, `backend/app/services/financial_math/fifo/engine.py`, `backend/app/services/portfolio/lots_analysis_service.py`, `backend/app/services/financial_math/portfolio/asset_groups.py` |
