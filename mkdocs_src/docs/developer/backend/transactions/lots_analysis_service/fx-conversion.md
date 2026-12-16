# 💱 FX Conversion {: #fx-conversion }

Every amount of the analysis is converted into `target_currency` at the rate of its own day. `FxRateResolver`
(`financial_math/lots/conversions.py`) is a thin prefetch and conversion helper: the service asks for rates, loads them
in one call, then converts without I/O. A figure whose rate is missing is never computed from the native amount.

---

## 🔧 The resolver

It reads its rates as steps: a rate changes only on the days a row is stored, so it asks for windows of days, never for
one conversion a day.

| Method | What it does |
|---|---|
| `need(currency, as_of_date)` | Asks the rate of one day; a day inside a window already asked adds nothing |
| `need_days(currency, first, last)` | Asks every day of `[first, last]`; nothing for a blank code, the target currency, a window that ends before it starts, or one asked already |
| `load(session)` | **One** `unit_rate_steps()` call ([FX Architecture](../../fx/architecture/rate-reads.md#unit-rate-steps)) for everything asked since the previous load; nothing new asks nothing |
| `convert(amount, currency, as_of_date)` | The amount at that day's rate. No currency means already in the target. No loaded rate → `None`, recorded as a gap |
| `convert_through(amount, currency, first, last)` | The amount at the rate of `first`, for a stretch over which the rate does not move; a missing rate is recorded as one span |
| `rate_change_days()` | The days a rate asked by window can differ from the day before (see [Change Days](change-days.md)) |
| `stale_pairs(day)` | The pairs valued on `day` from a stored rate older than the stale threshold |
| `missing_pairs()` | The gaps as `WACMissingPairInfo(pair, dates, ranges)`: one entry per `FROM/TO` pair, the movements' dates and the valuation spans |
| `read_only_copy()` | A copy per matching method (see [Two Methods, One Load](pipeline.md#two-methods)) |

**What `load()` keeps.** The rates as steps, answered on the asked days only (`AskedDayRates`,
`financial_math/fx_rates.py`): one map per load, and a day nobody asked has no rate. The values are, digit for digit,
those of one `convert_bulk()` unit per day, the contract of `unit_rate_steps()`.

**Currency codes.** Each currency is read as `Currency(code=…)` writes it: `usd` reads the USD rates, and a code
`Currency` refuses raises at load. A currency that is the target under another spelling (`eur` for `EUR`) converts at
exactly 1.

---

## 📋 What the service converts {: #what-the-service-converts }

- the lot's opening cost and opening unit price;
- each selected lot's reference price, from its currency at the lot's opening date (see
  [Reference Price](prices.md#reference-price));
- the opening rows of the event history (`BUY` / `ADJUSTMENT_IN`, `_build_opening_and_split_rows()`), from the **lot's**
  currency at the opening date: the opening unit price, and `opening_value`, the lot's original cost (the summary's
  `original_cost`, in the currency of `unit_price`);
- the closures, through `convert_closure()` only (see [below](#closure-conversion));
- the lot's state on each event row (`lot_unit_cost_before` / `_after`, `_lot_state_fields()`): the replay's cost ÷ units
  (`lot_state_unit_cost()`), from the lot's currency at its **opening** date, like every other cost of the lot. A split
  on a day of another rate leaves the total cost unchanged. A split stored as one row per broker reads, on each of its
  rows, the state of the whole split (`_whole_split_changes()`), never a state halfway between two brokers;
- the Gantt fragments' unit prices;
- the resolver's native marks, each at the date it values;
- the income, FEE / TAX amounts and the `BUY` / `SELL` amounts that weight the FEE / TAX split;
- the external flows of the performance history (`build_performance_history()`, which no analysis calls).

For the opening rows `collect_fx_needs()` registers the lot's currency on every opening event. The lot's currency is a
`BUY`'s own, or the cost basis's for an `ADJUSTMENT_IN` priced by its `cost_basis_override` (see
[`FifoLot`](../fifo_lot_engine/data-structures.md#fifolot)).

**One window per currency.** When an analysis reads the market series (`needs_market_series()`) or
`MARKET_PRICE_HISTORY` is requested, even alone, `collect_fx_needs()` asks one window per currency of the marks — the
price rows' and the `BUY` / `SELL` trades' — with `need_days(currency, computed_from, actual_to)`. The cost of a load
follows the rows stored, not the days asked.

**Per candidate day**, by design: the conversion of the day's mark, held until the next candidate day
(`convert_through()`), and the scan of `lot_change_days()` over the converted marks (see [Change Days](change-days.md)).
A run of days without a rate is recorded as one span.

---

## 🚫 No native fallback

A figure that needs a missing rate is `None`, or has no point. It is never computed from the unconverted amount.

| Figure | Without its rate |
|---|---|
| Daily valuation | `market_prices[date]` is `None`; the day has no point in either price series, and a still-open lot has no value or return point. Never at cost: only a day with no observation on or before it is valued at cost (see [Estimated-at-Cost Fallback](estimated-at-cost.md)) |
| Value and return histories | No point for a lot whose original cost (a SHORT: its proceeds) has no rate. The series stops the day before the first closure whose proceeds (a SHORT: its buy-back cost) have no rate |
| Performance history | ROI and TWRR are `None` from the date of a flow without a rate (`invalid_external_flow_from`) |
| Lot summary | See the list below |
| Gantt topology | `GanttSegmentSchema.unit_price` is `None` when the rate at the fragment's `start_date` is missing |
| Income, FEE, TAX | The pool is degraded and the figures it feeds are withheld (see [Economic events and degraded pools](economics.md#degraded-economic-pools)) |

- **Histories.** `_lot_value_basis()` and `_lot_snapshot_on_date()` are shared by both builders.
  `_closure_prefix(lot, closures, fx_resolver, leg)` (`financial_math/lots/histories.py`) returns the running sum of
  the converted leg by close date, and the date it stops at. In an emitted point, the income, fee and tax fields a
  degraded pool withholds are `None`.
- **Performance flows without a rate:** a `BUY` amount; an `ADJUSTMENT`-in's money (`_adjustment_native_cost()` /
  `adjustment_cash_flow_cost()`); a `SELL` closure's proceeds at the sale's date; a short sale's proceeds at its
  opening date; the cost of a purchase closing a short. `collect_performance_fx_needs()` registers each, none for an
  `ADJUSTMENT`-out, which has no value.

**Lot summary**, field by field:

- `original_cost`, `opening_unit_price`: `None` without the rate at the opening date;
- `cumulative_proceeds` (`known_cumulative_proceeds()`): `None` when one closure's closing rate is missing; for a SHORT
  lot, the opening-date rate;
- `realized_pnl` (`known_realized_pnl()`): `None` when one closure misses either of its two rates;
- `reference_unit_price`: `None` without the rate of its currency at the opening date, and then
  `reference_price_source` is `None` too;
- `total_value`, `pnl`, `market_pnl`, `total_pnl`, `cash_yield`, `total_return`, `net_total_pnl`, `net_total_return`,
  `annualized_return`: `None` when one of their inputs is unknown, an amount above or a withheld income, fee or tax;
- the estimated-at-cost branch values no lot without a converted cost.

**Reported once.** After every builder, `_report_gaps()` merges `missing_pairs()` with the WAC lines' gaps into
`data_quality` (see [WAC Lines](histories.md#wac-lines)); any of them turns a `COMPLETE` run `DEGRADED`.

- Only what is returned is converted, so the report holds no gap of a figure nobody reads.
- Event rows (`_build_lot_event_rows()`) are built only when `EVENT_HISTORY` is requested.
- The daily valuation covers the candidate days only for the value, return and market price histories
  (`daily_series`); a `LOT_SUMMARY` alone values just the last day.

The WAC lines do not go through `FxRateResolver`: `compute_average_costs()` converts each acquisition itself, at its own
date.

---

## 💱 Closures: each leg at its own date {: #closure-conversion }

A closure has two legs, and each converts in its own currency at its own date:

- **the lot's side**, from the lot's currency at the lot's `opening_date`: the opening rate, a LONG lot's purchase rate;
- **the closing side**, from the closure's `close_currency` at its `close_date`: the closing rate, a LONG lot's sale rate.

`close_currency` need not be the lot's: a lot moved to a broker of another currency is sold in that currency, and a
transfer leg leaving the scope hands its units over in the currency of its day's mark (see
[Closure currency](../fifo_lot_engine/matching.md#closure-currency)).

The rule has one home, `convert_closure(closure, lot, fx_resolver)` (`financial_math/lots/conversions.py`), which
returns a `ConvertedClosure` in the target currency:

| Field | Converted from |
|-------|----------------|
| `open_unit_price` | `closure.open_unit_price`, at the opening rate |
| `close_unit_price` | `closure.close_unit_price`, at the closing rate |
| `proceeds` | `closure.proceeds`, at the closing rate: a sale's cash or a scope-edge leg's value; 0 for an `ADJUSTMENT_OUT` read from the database and on a SHORT closure |
| `cost` | The leg given up. LONG: `quantity × open_unit_price` at the opening rate. SHORT: the closing purchase, `quantity × close_unit_price` at the closing rate |
| `realized_pnl` | `realized_gain(proceeds, cost)` (`financial_math/returns.py`). LONG: the `proceeds` above minus `cost`. SHORT: its opening sale, `quantity × open_unit_price` at the opening rate, minus `cost` |

- The Dashboard applies `realized_gain()` to its realized sales too (`portfolio_service.py`: proceeds at the sale date,
  cost at the purchase dates). Each caller sums in its own way: the Dashboard sums the sales it can value and reports
  the others; a lot with one unknown closure has an unknown realized P&L.
- The engine's native `LotClosure.realized_pnl` is never read: it is `None` whenever `close_currency` is not the lot's.
- A missing rate leaves `None` the figures that need it: `close_unit_price` and `proceeds` the closing rate,
  `open_unit_price` the opening rate, `cost` the rate of its leg, `realized_pnl` both.
- `need_closure_rates()` registers the two rates, `(close_currency, close_date)` and `(lot.currency, opening_date)`.
  `collect_fx_needs()` calls it for the lot summary, the return history and the event rows;
  `collect_performance_fx_needs()` for a LONG lot's `SELL` closures.

**Every reader goes through `convert_closure()`:**

- **lot summary**: `realized_pnl` (`known_realized_pnl()`) sums the closures' and is `None` as soon as one is;
  `cumulative_proceeds` (`known_cumulative_proceeds()`) sums a LONG lot's proceeds, and a SHORT lot's are its opening
  sale's, at the opening date;
- **value and return histories**: the running sums of `_closure_prefix()` — a LONG lot's `proceeds`, a SHORT lot's
  `cost`;
- **performance history**: the `SELL` closures' proceeds, its inflows;
- **event history**: the closure rows (`_build_closure_rows()`): `unit_price` and `close_unit_price` at the closing
  rate, `open_unit_price` at the opening rate, `proceeds` and `realized_pnl` as above.

**The broker of a closure row** is the broker the units leave: `FragmentInterval.broker_id` of the closure's
`fragment_id` (`fragment_brokers`, from `_build_lot_event_rows()`). The lot's `opening_broker_id` is used only for a
fragment without a broker (in transit) or unknown. A lot opened at A, moved to B and sold at B reads B on its `SELL` row.

**Market P&L.** The lot summary keeps `market_pnl = pnl − realized_pnl`. Every closure's cost converts at the opening
date, like `original_cost`. So a fully closed LONG lot has `market_pnl = 0` and `realized_pnl = pnl`, and the FX move
between purchase and sale is realized with the units, as on the Dashboard. A difference below `CONVERSION_DUST`
(`native_cash.py`, 1e-9) is the rest of the closures' divisions, and the summary counts it as 0. The theory page
[FIFO Lot Analysis](../../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)
works an example through.

!!! example "A lot bought in USD, sold in USD, reported in EUR"

    10 units bought at 100 USD when 1 USD = 0.90 EUR (cost 900 EUR), sold at 120 USD when 1 USD = 0.80 EUR (proceeds
    960 EUR). `realized_pnl` = 960 − 900 = +60 EUR: the price gain and the FX loss realized together.

**An `ADJUSTMENT_OUT` read from the database** has no value (see
[An `ADJUSTMENT_OUT` has no value](../fifo_lot_engine/matching.md#handover-at-cost)): every fragment closes at 0, the
closure realizes minus the lot's cost at the opening date, and the performance history counts no flow. Only a transfer
leg leaving the scope carries a value, the market value of its day in the mark's currency. Its proceeds convert at the
leg's date and realize against the lot's cost at the opening date.

---

## 🧪 Tests of the rates read as steps {: #tests-of-the-rates-read-as-steps }

- `test_services/test_financial/test_lots_fx_steps_parity.py` (`./dev.py test services roi-fifo-utils`): the rates read
  as steps against a reference copy of a resolver that hands `convert_bulk()` one unit per need. Same JSON
  (`generated_at` aside) over the books, windows and scopes of the change-days parity test, plus `fx-daily` in HUF and
  the 1900 book in USD.
- In the same file, the resolver alone answers alike on every asked day and on the days around it, digits and exponent
  included (`Decimal.as_tuple()`), with the same `missing_pairs()`. On the 1900 book in USD: at most 400 conversions
  handed to `convert_bulk()` and one or two `unit_rate_steps()` calls.
- `test_services/test_lots_analysis_pure.py` (`./dev.py test services lots-analysis-pure`): `TestFxRateResolverLoad`
  and `TestFxRateResolverNeedDays` stub `unit_rate_steps` where `conversions` reads it. They cover the pending windows of
  each load, the days a window answers and those around it it does not, nothing asked for a blank code, the target or a
  reversed window, and `collect_fx_needs()` asking the market currencies as windows.
