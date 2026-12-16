# 🧮 Estimated-at-Cost Fallback {: #estimated-at-cost-fallback }

A day with no observation on or before it values an open LONG lot at its cost. No observation means no `price_history`
close and no `BUY` or `SELL` with an amount among the loaded transactions. It is the per-day rule of the Dashboard's
`DailyStateBuilder._value_held_position()` (see
[Price Resolver — No observation: valued at cost](../price_resolver.md#valued-at-cost)).

The resolver carries every observation forward, so such days only come before the asset's first one. `_derive()` finds
them once, before the replays:

```python
calendar = DayRange(computed_from, actual_to)
at_cost_until = last_day_without_observation(price_series, calendar)
```

---

## 📅 The window {: #the-window }

- **`actual_to`** is the requested `date_to` (today when not given), never later than `latest_range_end()` (tomorrow,
  `utils/datetime_utils.py`). The histories walk to that end, so a far-future end would hold the instance. The
  response's `computed_date_to` carries the bounded end.
- **`computed_from`** is the first transaction's date, whatever its year. The histories are steps, and prices and
  rates are read on the days that change something: a transaction of 1850 or of year 1 costs its changes, not its
  days. The year-1 test holds the price series to 2,000 reads and the peak under 150 MB.
- From `computed_from` start `calendar`, the window `_load_prices()` reads, and the rates of the market series
  (`collect_fx_needs()`). The response's `computed_date_from` carries it.
- **`display_from`**, the first day the histories are cut from (see [Change Days](change-days.md)), is the requested
  `date_from` or `computed_from`. The response's `range` starts on the later
  of `display_from` and `computed_from`.

**`last_day_without_observation()`** (`financial_math/lots/prices.py`) returns the last day whose
`price_series.resolve()` is `MISSING`:

- the day before the first observation;
- `actual_to` when the asset has none;
- `None` when the first transaction's day already has one, a quote before it included.

`resolve(day).is_missing` is true up to the first observation and false after it, so the observed days are a tail of
the days. The function finds the first of them by bisection (`bisect.bisect_left()`): a few `resolve()` calls, whatever
the length of the history. The days valued at cost are `[computed_from, at_cost_until]`, whether or not the asset is
priced later.

---

## 📖 Who reads `at_cost_until`

| Reader | What it does with `at_cost_until` |
|--------|-----------------------------------|
| `build_value_history()`, `build_return_history()` | Pass `at_cost = current_date <= at_cost_until` to `_lot_snapshot_on_date()` (below) |
| `build_performance_history()` (no analysis calls it) | On such a day without a mark, values the open fragments in the scope at cost; a transfer that day moves the cost of its units (below) |
| `_build_lot_summaries()` | `estimated_mode = at_cost_until == actual_to`: the summary reads the end date only, so it is at cost only when the asset has no observation at all |
| Data quality | One `CURRENT_PRICE_ASSUMED_AT_COST` warning (`dataQuality.currentPriceAssumedAtCostRange`), `date_from = computed_from`, `date_to = at_cost_until`, when the method shows an analysis that reads prices (see below) |
| FX needs | When an analysis reads income (`needs_income_alloc`), every lot's currency at its opening date; `collect_performance_fx_needs(at_cost_until=…)` registers the same for every LONG lot of the performance history's replay |

The warning comes with an analysis of `needs_market_series()`: `LOT_SUMMARY` and the value and return
histories. There is none when `at_cost_until` is `None`, nor for `MARKET_PRICE_HISTORY`, even alone: it
values nothing at cost, and a day at cost has no point in it.

---

## 📈 In the value and return histories

`_lot_snapshot_on_date()` (`financial_math/lots/histories.py`) values a day without a `market_price` this way:

- a lot with no open quantity left is valued from its closures alone, on any day;
- on an `at_cost` day, a still-open LONG lot is worth `open_quantity × original_cost / original_quantity`, its cost
  converted at the opening date; a lot whose cost has no rate has no point (see [FX Conversion](fx-conversion.md));
- after `at_cost_until`, a `market_price` of `None` can only be a mark whose rate is missing: a still-open lot has no
  point that day, never one at cost.

The return history has no `relative_return` on an `at_cost` day.

!!! example "A lot opened before the first quote"

    An adjustment opens a lot of 10 at a cost basis of 50 on 1 March. The first quote, 60, arrives on 10 March. From 1
    to 9 March the lot is worth 500 (flat, no market P&L); from 10 March it is worth 600.

---

## 🧾 In the lot summary

In `lot_summary_figures()`, `estimated_mode` values the open quantity of a LONG lot at its residual cost, provided the
cost converts (`original_cost`, at the opening date, is not `None`; otherwise the lot is not valued):

```python
open_value = residual_cost(original_cost, lot.open_quantity, lot.original_quantity)
value_source = "ESTIMATED_AT_COST"
market_pnl = Decimal("0")
```

Outside `estimated_mode` the end date always has a mark, since every observation is on or before it. A lot's latest
mark is then `None` only when its rate is missing: the lot has no value and no `value_source`, as the
`LotSummarySchema.value_source` description says.

- `value_source = "ESTIMATED_AT_COST"` only for an asset with no observation up to the end date: held only through
  adjustments, or through transfers that gave no estimate, with no quote.
- `total_value`, `total_pnl`, `cash_yield`, `total_return` stay usable, as long as the proceeds and realized P&L they
  read convert (see [FX Conversion](fx-conversion.md)).
- `relative_return` stays `None`: there is no market price to compare with the reference.
- The report adds `CURRENT_PRICE_ASSUMED_AT_COST`, from the first transaction to the end date.

**A trade mark is a price.** Valuation uses it, `value_source` is then `MARKET_PRICE` (the label of any mark), and its
point in either price series carries `estimated=True`. A `BUY` or a `SELL` gives one, and so does an incoming
`TRANSFER`'s cost while the asset has nothing else
([Transfer cost as an estimate](../price_resolver.md#transfer-cost-estimate)).

An asset that arrived only by such transfers has no day at cost, and a point with `estimated=True` from its first
transfer. An `ADJUSTMENT` never gives one (see [Price Resolver](../price_resolver.md#the-daily-model)).

---

## 📊 In the performance history

`build_performance_history()` reads the same days at cost (no analysis serves it; see
[Performance history](histories.md#performance-history)). On a day `<= at_cost_until` without a mark, `_nav_at_cost()`
values the open fragments in the scope at their lot's cost at the opening date (`_cost_at_opening()`, the value
history's own rule). A day where one of them belongs to a SHORT lot, or its cost has no rate, has no NAV point.

A transfer that day moves the cost of its units, never an unknown market value:

- a leg read at the scope's edge brings its own cost basis when it arrives; when it leaves, handed over at its own cost,
  it moves the cost of the pieces it closes (`_boundary_leg_cost()`);
- a pair the replay holds whole, when it covers more brokers than the scope, moves the cost of the pieces of its pair
  (`_moved_cost()`, from the pair's fragments).

So the series starts on the first day held, ROI and TWRR are 0 while the position sits at cost, and the TWRR chain
holds the move from cost to the first price, as the ROI does. An asset with no observation has ROI and TWRR 0 every
day. Neither price series has a point on the days at cost.

A transfer leg is valued at its day's mark, or at cost on a day at cost. A leg left with neither — a mark whose rate is
missing, or a cost without a rate — sets `invalid_external_flow_from`: ROI and TWRR are `None` from its date on.
