---
title: "Pre-Frame / Frame Separation"
category: concept
updated: 2026-10-12
tags: [backend, portfolio, engine, performance, pre-frame, daily-state, computation-window, native-cash, fx]
related:
  - entities/portfolio-engine
  - entities/native-cash
  - concepts/inline-wac-computation
  - concepts/3-pool-cash-model
  - decisions/financial-math-single-average-cost
  - decisions/native-cash-daily-revaluation
  - problems/dirty-days-ignore-fx-only-moves
  - features/F-054
  - features/F-055
---

# Concept: Pre-Frame / Frame Separation

> **2026-11-07 lint: historical.** The pre-frame and `frame_start` were removed on 2026-10-17 by `2ad9a43b2` (MF-J1,
> «one daily replay, no pre-frame»): the engine replays every day from the first movement with the same rules and emits
> states from `date_from`; no production number changed, since every caller already ran from t=0. The page below
> describes the mechanism as it was; the current pipeline is in [[entities/portfolio-engine]].

## Definition

The portfolio engine divides its computation into two logically distinct phases:

- **Pre-frame** (`tx.date < t0`): processes all historical transactions before the requested start date. Updates accounting state (qty, WAC, cash, K/R/W pools) without performing any market valuation.
- **Frame** (`t ∈ [t0, t1]`): computes full daily portfolio states with market prices, FX rates, position values, and pool snapshots.

Introduced as an explicit design principle in `portfolio_engine_architecture_v2.md` and implemented in commit `c04b9367e` (2026-06-30).

## Motivation

Market evaluation (backward-fill price lookup, FX conversion) is expensive and needed only for days within the requested range. Historical transactions before `t0` only affect the _starting state_ — the initial qty, WAC, and pool values from which the frame calculation begins.

Without this separation:
- Computing a 3-month chart would require evaluating market prices for every day since portfolio inception
- The engine would be O(total_history × N_assets) instead of O(pre_frame_txs + frame_days × N_assets)
- Cache range extension would be impossible (you can't reuse pre-frame state across different t0 values)

## Pre-Frame Computation

For each transaction with `tx.date < t0`, in chronological order:

```
1. Update cash ledger (all tx types with amount ≠ 0)
2. Update quantity ledger: qty[(a, b)] += tx.quantity (for BUY, SELL, TRANSFER, ADJUSTMENT)
3. Update WAC inline:
   - BUY  → pool_qty += qty; pool_cost += cost; wac_new = pool_cost/pool_qty
   - SELL → sold_cost = qty × wac; pool_qty -= qty; pool_cost -= sold_cost
4. Update 3-pool (K/R/W) using event-driven rules
5. Accumulate realized gain/loss into period accumulators
```

*Since 2026-10-07, step 3 computes nothing in the loop:* the engine advances to the position's next average-cost step,
precomputed once before the replay by `compute_average_costs()` with every cost in the report currency at its
acquisition's date. The pool arithmetic is the same — see [[concepts/inline-wac-computation]] and
[[decisions/financial-math-single-average-cost]].

**What the pre-frame does NOT do:**
- Fetch or use market prices
- Compute market value
- Evaluate FX rates for valuation
- Build `DailyPortfolioState` or `DailyPositionState` objects
- Emit any chart data points

*Since 2026-10-11 (lot 41, F), one exception to the third point:* the pre-frame also replays every day on which the
rate of a foreign currency held as **cash** changes (`NativeCash.rate_change_days(None, t0 − 1)`), and revalues that
cash to its native balances at the day's rate — after the day's cash, before its pool rules
([[decisions/native-cash-daily-revaluation]]). Securities are still not valued. In the frame the same days become dirty
days. *Since 2026-10-16 (J CP-6, decision 28)* the frame also makes dirty the days on which a rate the day reads for its
securities or its cash in transit changes, every market-quote day and the first day a carried price turns stale
([[problems/dirty-days-ignore-fx-only-moves]]). In production the pre-frame is empty (`date_from=None`).

## Frame Computation [t0, t1]

For each day `t` in the requested range:

```
1. Apply transactions of the day (qty, WAC, cash, 3-pool)
2. Fetch price(asset, t) — backward-fill within the frame
3. Fetch FX rate(from_ccy, to_ccy, t)
4. Compute DailyPositionState per position:
   - market_value = qty × valuation_price × FX
   - cost_basis = qty × wac × FX       ← until 2026-10-07 (WAC in the asset currency × the day's rate)
   - cost_basis = C_T × qty / Q        ← since 2026-10-07: historical cost in the report currency T, no rate
                                         (cost_report_for(qty) of the position's average-cost step)
   - unrealized_pnl = market_value − cost_basis
5. Aggregate DailyPortfolioState (sum over positions in S)
6. Emit 3-pool snapshot (K, R, W at end of day)
7. Compute derived fields (NAV, book_value, unrealized_gain_loss)
```

Since 2026-10-07 only the market value uses the day's rate. `wac` is `C_T / Q`, in T; `wac` and `unrealized_pnl` are
`None` while the position's cost is incomplete (a missing rate or cost basis). A foreign position's `unrealized_pnl`
therefore includes the exchange-rate effect, which the engine splits per asset currency in
`DailyPortfolioState.unrealized_by_currency`.

## Valuation Price Hierarchy (Frame Only)

Within the frame, asset valuation uses a 3-tier fallback:

```
1. MARKET_PRICE     → PriceHistory backward-fill (last known close ≤ t)
2. LAST_BUY_PRICE   → last BUY transaction price across all visible brokers V(u)
                      (not restricted to selected brokers S)
3. MISSING          → excluded from NAV; data_quality flag raised
```

> 2026-11-07 lint: the 3-tier list above is the 2026-06-30 design. `ValuationSource`
> (`backend/app/services/financial_math/portfolio/models.py`) is today `MARKET_PRICE` → `LAST_TRADE_PRICE` (a
> trade-derived mark: BUY/SELL, same-day average, carried with staleness, from one unified price resolver) →
> `ESTIMATED_AT_COST` (no observation, known cost: counted at book cost as a declared estimate, J-17) → `MISSING`
> (`DailyStateBuilder._market_value_for` in `daily_state.py`). See [[entities/portfolio-engine]] and
> [[decisions/adjustment-is-never-a-price]].

The `LAST_BUY_PRICE` fallback is intentionally **broker-scope-independent**: it uses `V(u)` (all brokers visible to the user), not `S` (currently selected). This is because price is a property of the _asset_, not the broker.

> Example: user has Directa + IBKR. Dashboard filter = Directa only. Last BUY of VWCE was on IBKR. Valuation fallback uses that IBKR price as LAST_BUY_PRICE for VWCE in the Directa scope.

## Blob Cache Interaction

The pre-frame/frame separation enables range-aware blob caching:

```
blob = [ta, tb]      (previously computed range)
request = [t0, t1]   (new request)
```

If `[t0, t1] ⊆ [ta, tb]` and fingerprint is valid → **full cache hit**, reuse blob.

If `t0 < ta` → compute `[t0, ta-1]` (extend left):
- Need pre-frame state at t0 (recomputed from scratch)
- Merge with existing `[ta, tb]`

If `t1 > tb` → compute `[tb+1, t1]` (extend right):
- Pre-frame state at `tb+1` = last day of blob (already stored)
- Compute frame from `tb+1` to `t1` and merge

This makes dashboard range-switching (1W→1M→3M→1Y) efficient: switching to a longer range only computes the new left/right extension.

## Why Not Skip Pre-Frame?

The pre-frame cannot be skipped because the engine requires:
- **Correct qty at t0**: position sizes depend on all historical BUY/SELL/TRANSFER before t0
- **Correct WAC at t0**: used for cost basis and the 3-pool K/R split in the frame
- **Correct 3-pool state at t0**: K/R/W pools at start of frame depend on all prior DEPOSIT/WITHDRAWAL/SELL/DIVIDEND/etc.
- **Correct cash at t0**: all prior tx amounts sum to the starting cash balance

## Source files

| Role | Path |
|------|------|
| Engine implementation | `backend/app/services/financial_math/portfolio/daily_state.py` |
| Average-cost steps the replay follows (since 2026-10-07) | `backend/app/services/financial_math/average_cost.py` |
| Rate-change days of held foreign cash (since 2026-10-11) | `backend/app/services/financial_math/native_cash.py` |
| Pre-frame window tests (B3w, B10) | `backend/test_scripts/test_services/test_financial/test_portfolio_engine/test_foreign_cash_revaluation.py` |
| Math spec §3, §7 | `LibreFolio_developer_journal/librefolio/RoadmapV4_UI/phases/phase-09-subplan/Milestone_2/portfolio_engine/portfolio_engine_architecture_v2.md` |
| Blob cache spec §12 | `LibreFolio_developer_journal/librefolio/RoadmapV4_UI/phases/phase-09-subplan/Milestone_2/portfolio_engine/portfolio_engine_architecture_v2.md` |
| Architecture overview | `LibreFolio_developer_journal/librefolio/RoadmapV4_UI/phases/phase-09-subplan/Milestone_2/portfolio_engine/ARCHITECTURE_CURRENT_STATE.md` |
