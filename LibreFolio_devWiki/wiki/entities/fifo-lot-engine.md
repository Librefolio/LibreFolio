---
title: "FIFO Lot Engine"
category: entity
type: service
updated: 2026-10-12
tags: [backend, fifo, lots, fee, tax, dividend, engine, financial-math]
related:
  - entities/lots-analysis-service
  - entities/portfolio-engine
  - decisions/fifo-v4-income-eligibility-d1
  - decisions/fifo-v4-cost-allocation-ladder
  - decisions/fifo-v4-engine-architecture
  - decisions/fifo-v4-gross-net-status-model
  - decisions/financial-math-one-home
  - concepts/d1-income-eligibility-window
  - concepts/deterministic-cost-matching-ladder
  - concepts/fifo-lot-tracking
  - decisions/fifo-runtime-decision
  - features/F-056
  - decisions/lots-fifo-and-lifo-one-request
  - decisions/reward-income-in-kind
  - decisions/rewards-apart-or-in-lots
  - decisions/linked-charge-lots-step-zero
---

# FIFO Lot Engine

## Role

The canonical, pure (no I/O) engine that replays an asset's transaction history in FIFO or in LIFO order (`LotMatchingMethod`, since 1.4) to produce
per-lot quantitative state (open/closed lots, custody, quantity) **and**, as of v4, per-lot economic state
(allocated income, allocated fees/taxes, net metrics, orphan totals, and a 3-level audit trail). This is now
"the FIFO engine" referenced by [[decisions/fifo-runtime-decision]] and [[features/F-056]] — those older pages
previously pointed at `transaction_service.py`, which is stale (see History below).

## Location

`backend/app/services/financial_math/fifo/` (since 2026-10-12), three modules — imports flow models → eligibility →
engine:

- `models.py` (360 lines at the cut; 387 on 2026-11-07; 460 on 2026-12-10) — input and output types, dataclasses, the result, the `_require_*` validators;
- `eligibility.py` (34) — `eligible_income_quantity()`;
- `engine.py` (1 258 at the cut; 1 331 on 2026-11-07; 1 779 on 2026-12-10) — `FifoLotEngine`, `run_fifo_lot_engine()` and the private helpers.

Until 2026-10-12 one file, `backend/app/services/fifo_lot_engine.py` (~1550 lines; 1 604 before the move). Moved by
T-1's rename commit (`5dcfdec4f`, so `git log --follow` on `fifo/engine.py` keeps the history), then cut (`94901d98a`)
— [[decisions/financial-math-one-home]].

## Key Interfaces

- `FifoLotEngine.run(...)` — single public entry point; owns quantitative replay **and** economic
  pooling/allocation. No parallel/legacy income or cost path is allowed to coexist alongside it.
- Input: `FifoInputTransaction` (extended in v4 with `target_amount`/`target_currency` — see
  [[decisions/fifo-v4-engine-architecture]]).
- Economic audit dataclasses (v4, new): `EconomicEvent`, `EconomicAllocationGroup`,
  `TargetOperationAllocation`, `EconomicLotAllocation`, `LotEconomicAccumulators`.
- `analysis_status`: internal 3-state (`COMPLETE | DEGRADED | FAILED`), mapped 1:1 to the public
  `calculation_status` DTO field — see [[decisions/fifo-v4-gross-net-status-model]].

## Design Notes

- **Income allocation**: D-1 eligibility, broker-scoped, transfer-aware — see
  [[concepts/d1-income-eligibility-window]] and [[decisions/fifo-v4-income-eligibility-d1]].
- **Cost allocation**: distinct deterministic ladders for FEE vs TAX, same-day mixed BUY+SELL pools split by
  value-weight, crossing trades split cost by close/open quantity ratio, unmatched pools become asset-orphan —
  see [[concepts/deterministic-cost-matching-ladder]] and [[decisions/fifo-v4-cost-allocation-ladder]].
  Since 2026-11-20 (project 66) a **step 0** runs first: a charge linked to a replayed BUY/SELL goes alone to that
  trade's lots (`LINKED_TRADE`), and one linked to a DIVIDEND/INTEREST to the lots of the income's D-1
  (`LINKED_INCOME`); a parent after `replay_until` leaves it orphan — [[decisions/linked-charge-lots-step-zero]].
- **Currency model**: every `EconomicEvent` carries native **and** target amounts (Option B); the engine
  compares in target currency but never resolves FX itself — the calling service does, via `FxRateResolver`
  (`financial_math/lots/conversions.py` since 2026-10-12; before, the service's private `_FxRateResolver`).
  The native pool is canonical; the target pool total is derived by converting the native pool exactly once
  per pool, never by summing already-converted per-event amounts.
- **Gross math is untouched**: `original_cost`, `sale_proceeds`, `gross_income`, `open_value` etc. are never
  mutated by the economic-allocation work; net figures are always gross minus allocated fees/taxes, computed
  once. See [[decisions/fifo-v4-gross-net-status-model]].
- **Only asset-linked FEE/TAX enter this engine.** Rows with `asset_id = null` never reach it — they remain
  portfolio/broker-level, handled by [[entities/portfolio-engine]] instead.
- `FAILED` status is reserved for non-isolable quantitative (topology/replay) corruption; local economic
  issues (e.g. an orphan cost/income event) are `DEGRADED`, not `FAILED`. ~~The frontend still renders data
  under `FAILED` ("warn but show").~~ *2026-11-07 lint:* since 2026-10-17 (J-12, N81) the calling service withholds
  every lot figure of a `FAILED` replay and keeps only the replay-free analyses — see
  [[entities/lots-analysis-service]].
- **Matching method and day order (1.4).** `_broker_fragments()` is the one queue: per broker, by the lot's opening
  date then lot id, ascending in FIFO and descending in LIFO. A transferred lot keeps its purchase date (D10). Within a
  day, `_EVENT_PHASES` orders transfer departures 0, arrivals 1, splits 2, merged rewards 3, inflows (BUY, REWARD,
  ADJUSTMENT_IN) 4, outflows (SELL, ADJUSTMENT_OUT) 5, then by id. Inflows come before outflows in both methods (D4).
  A departure its broker cannot serve at the start of the day (no shorting, no split at either broker that day) waits
  whole for the day's inflows, then follows the method, with its same-day arrival (LIFO-1, road B of EX, 1.5).
  A REWARD opens a lot like a BUY at its value on receipt (`_apply_reward`). In the MERGED view (`RewardAllocation`)
  it merges into the lots held at D-1 (`_apply_reward_merge`). See [[decisions/lots-fifo-and-lifo-one-request]],
  [[decisions/reward-income-in-kind]], [[decisions/rewards-apart-or-in-lots]].

## Known Gotchas

- **Pre-v4 helper methods removed**: qbq-unsafe helpers like `value_for_lot()` were deleted as part of this
  work because they were not quote-base-quantity aware and risked silent bond-valuation errors; any external
  code still calling them needs to move to the qbq-aware service paths instead.
- ~~**`net_metrics_status` (`LotNetMetricsStatus`) is currently unreachable in practice**: the implemented service
  always falls back to the native amount on an FX miss and always computes a net value, so no real code path
  emits `UNAVAILABLE` today.~~ *2026-11-07 lint:* reachable since 2026-10-11 (`c171402d8`, "withhold pools without a
  rate"): `lots_analysis_service.py` sets `UNAVAILABLE` on every lot that a withheld economic pool reaches
  (`withheld_economics(...)`), and a missing rate no longer falls back to the native amount.
- **Portfolio Engine reconciliation is not implemented here**: this engine's fee/tax/income totals are not
  currently cross-checked at runtime against Portfolio Engine's independent accumulators — see
  [[decisions/fifo-v4-validation-and-scope]].

## History

| Date | Change |
|------|--------|
| v3 | Quantitative-only replay (open/closed lots, custody, quantity). No income/cost allocation. |
| 2026-07 (v4/v5, commits `ff7479a3b`, `e4d417381`) | Added economic pooling/allocation (D-1/broker-scoped income, deterministic FEE/TAX ladders, gross/net metrics, 3-state status, inline 3-level audit). Became the single canonical FIFO path — the old service-level income allocator was deleted. See [[sources/fifo-v4-fee-tax-integration]]. |
| 2026-10-12 (`5dcfdec4f`, `94901d98a`) | T-1: moved into the financial math layer as `financial_math/fifo/`, then cut into `models`, `eligibility`, `engine`; no behaviour change (`roi-fifo-utils` 652 before and after). See [[decisions/financial-math-one-home]]. |
| 2026-11-12 (`7020ca121`) | Project 69: `LotMatchingMethod` FIFO/LIFO; inflows before outflows within a day, in both methods. |
| 2026-12-14 (K8 of 1.5) | LIFO-1: a departure bought on its own day waits for the day's inflows (`_waits_for_the_days_inflows`); before, `FIFO_SOURCE_QUANTITY_MISSING` and a FAILED analysis. |
| 2026-11-23/24 (`df52415ef`, `2fb54c46a`) | Project 79: REWARD opens a lot at its value on receipt, income on D-1 lots or its own (`REWARD_OWN_LOT`); MERGED view (`REWARD_MERGE`, phase 3). |
| 2026-11-20 (`caeebf709`, `b8d3d43aa`, `714b8fb44`, `deee90d87`) | Project 66: step 0 for linked charges (M1, M1b, M2, M2b), before the pools; conservation unchanged. See [[decisions/linked-charge-lots-step-zero]]. |
| 2026-12-15 (`c0b9094c7`) | 1.5: income paid after the last sale goes to the lots of the last day held, up to 90 days — [[concepts/d1-income-eligibility-window]]. |
| 2026-12 (`5fdf9ce18`, `ed4682470`) | 1.5: a charge linked to a reward, and a free TAX of its day or the day after, follow the reward's income; the lots apart and joined give the same totals. |

## Source files

| Role | Path |
|------|------|
| Engine | `backend/app/services/financial_math/fifo/engine.py` (the replay), `backend/app/services/financial_math/fifo/events.py` (the events and their order in a day), `backend/app/services/financial_math/fifo/economics.py` (the economic stage) |
| Types and results | `backend/app/services/financial_math/fifo/models.py` |
| Income eligibility | `backend/app/services/financial_math/fifo/eligibility.py` |
| Orchestration service (calls the engine) | `backend/app/services/portfolio/lots_analysis_service.py` |
| Public DTO | `backend/app/schemas/portfolio/lots.py` |
| LIFO and reward tests | `backend/test_scripts/test_services/test_financial/test_lifo_lot_engine.py`, `backend/test_scripts/test_services/test_financial/test_fifo_reward.py`, `backend/test_scripts/test_services/test_financial/test_fifo_reward_merged.py` |
| Engine-level tests | `backend/test_scripts/test_services/test_financial/test_fifo_lot_engine.py` |
| Developer docs | `mkdocs_src/docs/developer/backend/transactions/fifo_lot_engine/index.md` |
| User-facing doc | `mkdocs_src/docs/financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.en.md` |
