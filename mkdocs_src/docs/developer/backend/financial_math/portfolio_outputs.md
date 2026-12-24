# 📊 What the Engine Result Carries

Beside the daily states, a `PortfolioCalculationResult` carries the prices the replay used, how each closed row
closed and the position frames. The series and allocations the app shows are built from these, never from a replay of
their own.

---

## 🏷️ An Asset's Mark on a Day {: #asset-marks }

`marked_price()` (`portfolio/marks.py`) is the one rule of «an asset's mark on a day» as the portfolio values it:
the mark of the asset's `AssetPriceSeries`, a trade mark restated to current units through the splits since it was
observed, in its own currency (`MarkedPrice`). `DailyStateBuilder._market_value_for()` values every holding with it.

The result carries the same rule for its readers: `PortfolioCalculationResult.marks`, an `AssetMarks` (`None` when
`calculate()` returns early), holding the replay's mark series, splits, `quote_base_quantity` and rates.

| Method | Answer |
|---|---|
| `price_at(asset_id, day)` | the mark the valuation read |
| `last_market_price_at(asset_id, day)` | the last market quote on or before `day`; a later trade observation does not move it |
| `in_target(amount, currency, day)` | the amount converted at `day`'s rate, as the valuation converts a mark |

It answers on the engine's days only, `first_day` … `last_day`, since its rates are the ones the engine asked
(`AskedDayRates`): any other day is `None`, in any currency.

`portfolio_service` reads the holdings' unit prices and their one-day changes (`price_change_1d`,
`gain_loss_change_1d`, `gain_loss_change_1d_percent`) through it, with no price query or conversion of its own. The day
before's price is `last_market_price_at(day − 1)` converted at the rate of `day − 1`, not at the rate of the quote's
own date, so a foreign quote that did not move shows only that day's rate move. On the replay's first day there is
none.

---

## 🚪 How a Closed Row Closed {: #closed-by }

A row closed at the period's end (`is_fully_sold`) says how. `closed_by` is the type of the movement that last took its
quantity, at the run's share, within the dust threshold: `SELL`, `TRANSFER` or `ADJUSTMENT`, and `BUY` for a short bought
back. Units received as a reward that close a short name none
(`holding_window.closing_move`, the same close `closed_position_window` dates; a split never closes).

A `TRANSFER` names the broker its units went to, `closed_to_broker_id`: the paired leg's (both legs carry
`related_transaction_id`), when the user can read that broker, asked for or not. An orphan leg or another user's broker
names none, and so does a closed short: the units that came in closed it here. So the Performance panel tells a sale from a move: a position moved whole from A to a selected B is held at
B, not sold at A. No figure changes.

!!! example "Which movement closed it"

    10 units at broker A. Move 6 to B, then sell 4: `closed_by` is `SELL`. Sell 4, then move 6 to B: `TRANSFER`, with
    `closed_to_broker_id` = B.

Tests: `test_closing_move.py` (`test_financial_math/`), `test_closed_by.py` (`services closed-by`).

---

## 🧩 Position Frames {: #position-frames }

With `include_positions` (`calculate()`, part of the blob-cache key) or `compute_position_frames` (the builder), the
result carries `position_frames`. Off by default.

For each held position, `PositionFrame`s hold `broker_id`, `asset_id`, `start`, `end` (included), `quantity` at the
owner's share, `market_value`, `cost_basis`, `cost_complete`, `valuation_source` and `unrealized_pnl`: the values
`_build_position_state()` gives each day, merged while none of them changes (Decimals compared with their exponent).

- A frame changes only with its own position: a quote of another asset does not split it.
- A position not held on a day has no frame there, so a closed position simply ends.
- The frames are grouped in the order the replay first met each position, each group by start. Summing from
  `Decimal("0")`, in that order, the market values (not None) of the frames covering a day gives that day's
  `market_value` exactly.

---

## 🧮 Held Positions {: #held-positions }

A position is held when its quantity, at the owner's share, is past `QUANTITY_DUST_THRESHOLD`
(`platform/data_quality_thresholds.py`, 0.00001 units) either way, owned or [sold short](#short-positions).
`short_positions.is_open()` is the one predicate: the day's valuation, the holdings, the Performance rows
(`PortfolioService.get_positions_contribution()`) and the position series ask it.

The builder asks it at the snapshot at the end of `period_start`
(`position_states_start`), at the one of `date_to` (`position_states_end`) and in the day's valuation loop. A residual
within the threshold has:

- no market value, no cost in `open_cost_basis`, no `by_asset` or `by_type` amount, no part of its broker's
  `nav_contribution`, no frame and no snapshot entry;
- when unpriced, no effect on `missing_price_asset_ids` or `nav_complete`.

Its cost leaves the open cost basis without a sale, so the period identity puts it in the residual Other
([§7](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/period-contribution.md#7-period-contribution)).
The quantity itself stays in `cumulative_qty`: dust is a rule of valuation, not of the ledger.

!!! example "A dust residual"

    A sale of 9.99999 of 10 units bought at 100 000 leaves 0.00001, worth 1.20 at 120 000 and costing 1.00. The NAV
    leaves it out, Σ rows' ΔUGL equals the portfolio's, and Other is −1.00.

### ⬇️ Short Positions {: #short-positions }

A quantity below zero, beyond the same dust, is a short: units sold without owning them, that will have to be bought
back. The valuation loop values it as any position, so its value is below zero and lowers the NAV. A position is one
asset at one broker, and `portfolio/short_positions.py` holds the rule every reader takes.

- Its book cost is what the sale brought in, with the minus sign. Its unrealized gain is still value less cost.
- Without a price on a day it is missing, as an owned position is: never 0.
- `by_asset` holds the net, with its sign. `short_by_asset` holds the short part alone, position by position: an asset
  owned at one broker and short at another keeps the two apart, and what is owned is `by_asset` less `short_by_asset`.
- `by_type`, `by_sector` and `by_geography` hold owned units only: a debt has no sector.
- In a P&L candle its high and low are swapped: the asset's highest price is the short's worst.

!!! example "A short, day by day"

    1 000 of cash, 10 units sold short at 50. Cash is 1 500 and the short −500: NAV 1 000, P&L 0. At 55 the short is
    worth −550 and its cost is −500: the unrealized gain is −50 and the NAV 950.

**In a row.** A holding and a Performance row carry `direction`, `LONG` or `SHORT`; a short's quantity, value and cost are
below zero, and its average price is the price it was sold at.

- Every percentage divides by the size of the base: what the sale brought in, or the value at the period's start.
- A short can lose more than its base. A return at or below −100 % has no annualized one.
- A short has no Yield on Cost.

**In a group.** A type, a family, a sector, a country, a class, a cell of the matrix, a band of the history and a header of
the treemap count owned units only (`owned_by_asset()`): a short never makes its own group smaller.

- `short_positions` holds the shorts apart: their total, and one item per asset. An item sums the asset's short positions,
  never its net. A short without a value leaves its item and the total None.
- The shares stay shares of the net value: they divide by the slices plus the shorts (`base_with_shorts()`), so they may
  add up to more than 100.
- A history has one last component, `Short`, below zero, in every dimension, the asset one included.

**One row for the asset** (the Dashboard's «Globale» view, `asset_groups.py`). An asset owned at one broker and short at
another is one net row, `LONG` or `SHORT` by its net quantity and `LONG` at zero. Its percentages divide by the sum of the
sizes of the two bases (`weights.sum_of_sizes()`), and it has no average price.

!!! example "Owned at one broker, short at another"

    10 units bought for 800 at broker A, 5 sold short for 480 at broker B, price 100. The net row has 5 units, a value of
    500 and a gain of 180: 14.06 % of 1 280, not 56 % of 320. The slice of the asset is 1 000, and `short_positions` says
    −500.

**What leaves shorts out.** The planner's current holdings, a bond's coupon calendar and the quantity an income is paid on
(`holding_window.holding_spans()`, `quantity_at_start_of()`) know owned units only.

Tests: `test_daily_state_dust_threshold.py` (the engine) and `test_positions_contribution_dust_identity.py` (the
Performance table against the summary); `test_portfolio_short_positions.py` (the engine's shorts) and
`test_portfolio_short_rows.py` (rows, slices, history and series).

---

## 📈 The Positions Chart {: #positions-chart }

`position_series.build_position_series()` turns the frames of the chosen positions into one series each, as steps (a
point holds from its `date` to its `through`). Besides the frames it reads the realized sales, the internal transfers,
the cost of what was bought (`acquisitions_from_average_costs()`) and the income and costs by day
(`NativeCash.position_flow_steps()`).

**`pnl`.** On a day it is the Performance row's `period_pnl` of the period from `date_from` to that day, by the same
function (`contributions.position_period_pnl`), so the last point of a series is the table's row.

**`base`**, the capital the percent is on:

- the value at `date_from` in absolute terms, plus the cost of what is bought after it;
- plus what an internal transfer brings in: at its value on arrival when the period splits its tract
  (`contributions.counted_tract`; the units' pnl is then measured from that value), else at the cost moved, as the
  table's base does;
- plus what a short sale brings in; buying back never lowers it, as a sale never does;
- a base that is 0 or unknown gives no percent.

**One copy of each rule.** The sales it reads are the table's, `period.period_realized_sales`, and the tract of a
transfer is `contributions.transfer_tract`.

**The steps.** They cover every calendar day of a position from its first to its last day, without a gap.

- The days a position's figures can change on are those of its inputs: a frame starting or ending, a sale, an income
  or a cost, a purchase, a transfer's tract or arrival, the period's start. Each is read by a lookup.
- Two consecutive points with the same figures, down to the exponent of each Decimal, are one
  (`series_steps.steps_from_rows`). Expanding every point over its days gives the daily series field for field; a date
  typed in the year 1 costs what the changes cost, not 740 000 points.

**Edge cases.**

- A position below the dust threshold is not [held](#held-positions), and its point is 0, as in the engine's day totals.
- A closed position ends the day it went to 0, with its final pnl: a sale for owned units, a purchase for a short.
- Units sent to another broker of the scope stay the sender's until they arrive, so its series goes on to the arrival,
  holding the pnl of the last day held, and the tract settles it there.
- An asset asked without a broker is the sum over the brokers that held it: the tracts of a transfer between them
  cancel, and what it brings in is not new capital.
- A value that is not known leaves `market_value` None and `pnl` the sum of the parts that are known, with `complete`
  False, as the row does.

`PortfolioService.get_positions_series()` reads the page's run (`_engine_run()`,
[one run per page](portfolio_engine.md#one-run-per-page): the report of the same period built it, and the blob cache
keeps it between two selections) and serves `POST /api/v1/portfolio/positions-series`.

---

## 🧬 The Lots' Histories as Steps {: #lots-histories }

The seven daily series of `POST /portfolio/lots/analysis` follow the same idea. Each row holds from its `date` to its
`through`, both included, inside the response's `range`, and the analysis never walks the calendar: the builders run
only on the days the converted market price or an event can change (`lots/change_days.py`), and `history_steps` merges
identical rows, with the exponent of every Decimal. Expanding the steps gives the daily answer field for field; a
missing rate is a gap. Details: [Change Days](../transactions/lots_analysis_service/change-days.md#change-days).

---

## 🥧 Allocation {: #allocation }

**The asset dimension.** Each state carries `by_asset`: asset id → the held market value summed into `market_value`,
every broker, no cash. A slice is its owned part, without what is [sold short](#short-positions). `DerivedViewsBuilder.build_asset_allocation_current()` and `build_asset_allocation_history()`
turn it into allocation slices named by the caller (`id` = the asset id), plus the Liquidity slice of `by_type` (cash
and cash in transit): the report's `summary.allocation_by_asset` and `allocation_history.asset`.

**Slice percentages.** Every allocation dimension — type, sector, geography, asset; current and history — takes its
percentages from `weights.slice_percents()`: each slice's amount over the signed sum of the day's slices, plus the
shorts if there are any, × 100, unrounded, in the mapping's order. `DerivedViewsBuilder` rounds them to 0.01 (`percent_cents()`).

- **A slice keeps its sign.** With negative cash and a positive sum, the cash slice is below zero and the others add up
  to more than 100.
- **A sum at or below zero** gives no slice a share: `slice_percents()` returns None for every slice and
  `percent_cents()` keeps it. `name`, `amount`, `id`, `emoji` and the order (by amount, descending) are unchanged.
- **An empty allocation** has no slices.

!!! example "Three allocations"

    - `{Stock: 1500, Liquidity: −500}` → 150 / −50.
    - `{Stock: 500, Liquidity: −500}`, stocks bought on an overdraft → None / None.
    - `{Liquidity: 0}`, an emptied portfolio → None.

**The contracts carry the None.** `AllocationItem.value` (`schemas/portfolio/summary.py`, also inside
`AllocationHistoryPoint.components`) and the AI Export `AllocationSlice.percent`
(`ai_export/components/payloads/portfolio_broker.py`) are nullable, serialised as JSON null. The broker concentration
context sorts a slice without a percent as 0 (`_map_slices()`).

Tests: `test_weights.py`, `test_allocation_non_positive_sum.py` (the views) and
`test_allocation_non_positive_sum_report.py` (through `PortfolioService`).
