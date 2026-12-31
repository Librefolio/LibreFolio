# 🔌 Average-Cost Callers {: #callers }

These callers run [`compute_average_costs()`](average_cost.md#compute-average-costs) directly; everything else reads
their output. `wac_pool_holding()` (`portfolio/wac.py`) calls it too, on the facade's pool, to tell why an Auto
average is 0 (see [Nothing to average](auto_modes.md#nothing-to-average)).

| Caller | Positions | `report_currency` | `asset_leg` |
|--------|-----------|-------------------|-------------|
| `PortfolioCalculationEngine.calculate()` (`financial_math/portfolio/engine.py`) | `build_cost_positions()`: one per `(asset_id, broker_id)` | The report's target currency | `True` |
| `compute_wac_iterative()` (`portfolio/wac.py`) | The one `(broker, asset)` asked for | The override, or `determine_target_currency()` | `False` |
| `LotsAnalysisService` (`portfolio/lots_analysis_service.py`) | One per broker, plus `"__all__"` pooling every broker in scope | The analysis `target_currency` | `False` |

---

## ⚙️ Portfolio engine {: #portfolio-engine }

```mermaid
flowchart LR
    CT["classified transactions"] -->|"build_cost_positions()"| CP["CostPosition per<br/>(asset, broker)"]
    CP -->|"one call"| AC["compute_average_costs()"]
    AC --> DSB["DailyStateBuilder<br/>_next_cost_step()"]
    DSB --> Out["daily states<br/>realized sales"]
```

1. `build_cost_positions(classified_txs, asset_currencies, target_currency, split_linked_tx_ids, date_to)`
   (`financial_math/portfolio/derived_views.py`) turns the classified transactions into one `CostPosition` per
   `(asset_id, broker_id)`. Quantity and cost are scaled by the owner's share, in classification order (date, then
   id), the order the replay visits them, without the transactions after `date_to`.
2. `PortfolioCalculationEngine.calculate()` makes **one** `compute_average_costs()` call for the whole scope before
   the daily replay, and hands the result to `DailyStateBuilder(average_costs=...)`.
3. `DailyStateBuilder` (`financial_math/portfolio/daily_state.py`) replays each position's steps through
   `_next_cost_step()`. The step must belong to the transaction being replayed (same movement id and date): a
   mismatch is a bug, never data, and raises `RuntimeError`.

No cost is converted in the daily loop. `_preload_fx_rates()` (`financial_math/portfolio/engine.py`) asks for no
acquisition-date rate, and no rate at all for an outgoing `ADJUSTMENT`, which has no value.

### 📦 What the replay takes from the steps

| Output | Source |
|--------|--------|
| `DailyPortfolioState.open_cost_basis` | Σ `cost_report_for(qty)` over the held positions: historical cost in the target currency (its known part) |
| `DailyPositionState` | `wac` per unit in the target currency (`None` while the cost is incomplete), `wac_currency` (the target currency), `cost_basis`, `unrealized_pnl`, `asset_currency`, `wac_asset`, `cost_complete` |
| Value of a held position the price resolver cannot mark (`ESTIMATED_AT_COST`) | `cost_report_for(qty)` of a pool complete on the report leg; an incomplete pool leaves it `MISSING` (see [Price Resolver](../price_resolver.md#valued-at-cost)) |
| `DailyPortfolioState.unrealized_by_currency` | `UnrealizedSplit(asset, fx, unsplit)` per asset currency (see [below](#unrealized-split)) |
| `EngineEndState.wac_pool_qty` / `wac_pool_cost` | Quantity and historical cost of the last replayed step |
| `PortfolioCalculationResult.average_costs` | The whole `AverageCost` map, for the services that read it |

`unrealized_pnl` is `None` without a market value or with an incomplete cost, and 0 for a position valued at cost.

In-transit assets with a frozen cost (`cost_basis_amount`) are converted at the **arrival date**, as the destination
pool books them, instead of every day of the transit.

### 💸 Realized sales

`PortfolioCalculationResult.realized_sales` holds one `RealizedSale` per disposal of units held
(`_realized_disposal()`), and one per buy-back of a [short](average_cost.md#short) (`_realized_buy_back()`):

- **A `SELL`.** Its `proceeds` are the amount converted at the sale date (`_realized_sale()`), scaled by the share;
  `None` when they cannot be converted. Of a sale that also opens a short, only the units held count, with their part
  of the proceeds; one that only opens a short realizes nothing.
- **An outgoing `ADJUSTMENT` not linked to a split.** Its `proceeds` are 0, whatever cost basis the row holds: it has
  no value, so it realizes minus the cost it gives up.

- **Units that buy a short back**, whatever brings them in (`buy_back=True`). `proceeds` are the basis released, `cost`
  what those units cost.

The two cash pools of a broker follow the cash, not the basis. What a sale brought in for units not held waits in the
capital pool (`owed` in `DailyStateBuilder`) and leaves it at the buy-back; a short opened by a transfer or an adjustment
put nothing there, so its buy-back is paid like a purchase, returns first. A buy-back never counts as acquisition funding.

`cost` of a disposal is the historical cost the step removed; `cost_complete` is the completeness of the pool before
the disposal.

### 🏦 Capital moved by in-kind rows

- **Priced in-kind `ADJUSTMENT`s** (`_is_capital_adjustment()`). In: the cost the step added (`ADD` steps of an
  incoming row with a cost basis). Out: nothing. An outgoing `ADJUSTMENT` moves no capital, whatever cost basis the
  row holds; its `RealizedSale` realizes minus the cost the step removed.
- **A `TRANSFER` of a security with no price at all**, in two cases:
    - *An orphan leg.* It moves the cost its own step moved (`moved_cost_report`) in or out of the scope's capital:
      the book cost both ways, like an incoming in-kind `ADJUSTMENT`. An unknown cost counts as zero, the pool's
      convention: a leg out of a pool of incomplete cost (a `MISSING` holding) still takes its known cost out, and
      nothing is left in capital once the units are gone.
    - *An internal pair between two brokers.* The per-broker flow is the cost the receiving leg's step added
      (`_movement_cost_step()` on the receiving leg), rescaled from the receiver's share to the sender's, whether or
      not the receiver's pool is complete. An arrival of unknown cost adds 0, so there is no flow.

## 💱 Unrealized split by currency {: #unrealized-split }

For the positions in assets priced in currency A, reported in T, with `r(t)` the A→T rate of the day and `C_A`, `C_T`
their historical cost in A and in T, every daily state holds in `unrealized_by_currency[A]` the sum over those
positions of:

| Part | Formula | Meaning |
|------|---------|---------|
| `asset` | `MV − C_A × r(t)` | What the assets did in their own currency, at the day's rate |
| `fx` | `C_A × r(t) − C_T` | What the exchange rate did to their cost |
| `unsplit` | `MV − C_T` | Positions that cannot be split that day: no market value, no rate, or a cost incomplete on either leg |

For A = T the whole `MV − C_T` goes to `asset`: `fx` is always zero. Summed over the currencies, the parts equal
`market_value − open_cost_basis` exactly.

A position valued at its book cost (`ESTIMATED_AT_COST`, no price at all) adds to no part
(`_add_unrealized_part(..., at_cost=True)`). Its `MV − C_T` is zero by construction, and splitting it would invent an
asset part and an exchange-rate part of opposite sign. Its currency keeps its entry.

!!! example "A dollar stock seen in euros"

    You paid 1,000 USD for a stock when 1 USD = 0.90 EUR: `C_A = 1,000`, `C_T = 900`. Today it is worth 1,100 USD
    and 1 USD = 0.95 EUR, so `MV = 1,045`. `asset = 1,045 − 950 = 95`, `fx = 950 − 900 = 50`; together 145 = 1,045 − 900.

`PortfolioService` turns two of these states into `PortfolioSummary.period_unrealized_breakdown`
(`_unrealized_breakdown_rows()` in `portfolio/engine_facts.py`). Each `UnrealizedBreakdownRow(kind, asset_currency,
period_delta)` holds the change between the last state on or before `date_from` (zero without one) and the state at
the end date. These are the same two states as `period_unrealized_gain_loss_delta`, so the rows add up to it exactly.

Row order:

1. an `asset` row for every currency, the report currency first, then alphabetical;
2. an `fx` row for every other currency;
3. an `unsplit` row only for a currency whose unsplit part is non-zero at either boundary.

The list is empty when there is no unrealized delta.

## 🩺 Movement-level FX channel

`PortfolioCalculationResult.missing_fx` (`{"FROM/TO": {dates}}`) collects every conversion a movement needed and could
not get, at the date the movement happened: the average costs' `missing` (both legs), cash amounts, external cash
flows and the in-transit asset cost.

Valuation failures stay per day in `DailyPortfolioState.missing_fx_pairs`. The
[Data Quality Banner](../../../frontend/data-quality-banner/rules.md#where-missing-fx-pairs-come-from) page explains how
both reach the Dashboard.

---

## 📊 PortfolioService

- **Realized of the period.** `period.period_realized_sales()` (`financial_math/portfolio/period.py`) keeps the
  engine's `realized_sales` (disposals and buy-backs) dated in `(date_from, date_to]` whose proceeds and
  cost are both known; realized = Σ (proceeds − cost). A disposal left out is reported instead: its pair, or the cost
  basis its pool lacks. There is no per-sale WAC query.
- **The base of a position's percentages.** `contributions.acquisitions_from_average_costs()`
  (`financial_math/portfolio/contributions.py`) reads the run's `average_costs` step by step: a purchase and a reward
  enter at their cost, a sale that opens a short at its proceeds, a step of unknown cost as `None`.
- **Period-boundary values** (positions contribution). Each row reads the engine's positions at the end of the
  period's first day (`held_spans.positions_held_on()`) and of its last (`position_states_end`): the end cost only when
  `cost_complete`. `unrealized_pnl` is `None` while the cost is
  incomplete, so no partial cost enters an unrealized figure.
- **Holdings.** `wac_per_unit` is the historical WAC already in the report currency (`None` while incomplete). It is
  also the Yield on Cost denominator, which therefore needs no conversion at the end date.
- **Data quality.** `_engine_missing_fx_pairs()` (`portfolio/engine_facts.py`) and `_missing_cost_basis_assets()` feed
  `build_data_quality_report()` (`financial_math/portfolio/data_quality.py`): missing pairs and `MISSING_COST_BASIS`.

---

## 🔬 Lots analysis

`LotsAnalysisService` draws its broker and cumulative WAC lines from one `compute_average_costs()` call and reports
their gaps (missing rates, unknown costs); see
[Lots Analysis Service — WAC lines](../lots_analysis_service/histories.md#wac-lines).

---

## 🏦 Broker page {: #broker-summary }

The broker page has no summary route of its own:

- it reads the broker's own fields, with the caller's `user_role` and `user_share_percentage`, from
  `GET /brokers/{broker_id}`;
- its cash per currency and its positions (quantity, cost, value and the pairs missing for that cost) come from the
  portfolio report, `POST /portfolio/report` scoped to the broker (`summary.by_broker[].cash_balances`).

The cost is the engine's, so it is computed by `compute_average_costs()` like every other figure of this page.

`TransactionService.get_balances_at_end_of()` is a separate query: it sums a broker's cash through the
financial-math layer (see [Balance Queries](../service/balances.md#balance-queries)).

---

## 🩺 Diagnostics {: #diagnostics }

What each caller does when part of a cost is missing:

| Gap | Engine and Dashboard | Facade | Lots analysis |
|-----|----------------------|--------|---------------|
| No rate on or before a purchase date | The position's `wac` and `unrealized_pnl` are `None`, the open cost basis keeps the known part; the pair and dates reach `summary.missing_fx_pairs` and a `MISSING_FX_MARKET` / `MISSING_FX_RATES` issue | `wac=None` and `wac_missing_pairs`; in a batch, a `wacFxUnavailable` issue | No point on the days the pool is incomplete; the pair reaches `data_quality`, status `DEGRADED` |
| `TRANSFER` / `ADJUSTMENT` adding quantity without `cost_basis_override` | `MISSING_COST_BASIS` warning; the position's `wac` and `unrealized_pnl` are `None`; the units count at zero in the open cost basis | Counted at zero: an `add_zero_cost` row dilutes the WAC | No point while the pool is incomplete; `MISSING_COST_BASIS` for the analysed asset, status `DEGRADED` |

Units sold beyond the pool open a [short](average_cost.md#short) everywhere. The daily replay still leaves a negative
quantity out of the portfolio's value, and the facade answers a WAC of 0 while nothing is held.
