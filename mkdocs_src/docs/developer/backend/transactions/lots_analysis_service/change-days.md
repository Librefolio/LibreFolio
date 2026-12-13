# 📆 Change Days {: #change-days }

The seven daily builders — `build_value_history()`, `build_return_history()`, `build_price_history()`,
`build_market_price_history()`, `build_broker_wac_history()`, `build_cumulative_wac_history()` and
`build_performance_history()` — run only on the **change days**: the days on which one of their series can change
(`financial_math/lots/change_days.py`). Between two change days every figure repeats, so the answer is a list of
steps, and its cost follows the changes, not the age of the book.

```mermaid
flowchart LR
  E[event dates<br/>of every replay] --> P[price_candidate_days]
  P --> V[valuation maps<br/>on those days]
  V --> C[lot_change_days]
  E --> C
  C --> B[builders]
  B --> S[history_steps]
```

`_derive()` computes them once, after the two valuation maps, and hands them to every builder as its `history_dates`:

```python
event_dates: set[date_type] = set()
for replay in replays:
    event_dates |= self._event_dates(inputs, replay)   # analysis_event_dates(...) of that replay
candidate_days = price_candidate_days(
    first=computed_from,
    last=actual_to,
    observation_dates=price_series.observation_dates,
    rate_days=fx_resolver.rate_change_days(),
    event_dates=event_dates,
    at_cost_until=at_cost_until,
)
...
change_days = lot_change_days(
    days=candidate_days,
    market_prices=market_prices,
    estimated_market_prices=estimated_market_prices,
    at_cost_until=at_cost_until,
    event_dates=event_dates,
)
```

!!! example "An old book, a short window"

    A lot bought on 2 January 1900 and read from 16 January to 15 February 2021 has about 44,000 calendar days behind
    it. Valued only on its change days, the reading stays under the parity test's budget of 400 calls of the per-day
    snapshot helpers (`_lot_snapshot_on_date()`, `_open_value_on_date()`).

---

## 🗓️ Candidate days {: #candidate-days }

`price_candidate_days(*, first, last, observation_dates, rate_days, event_dates, at_cost_until)` returns the days of
`first..last` on which the converted market price, or a figure built on it, can differ from the day before:

- the first and the last day;
- every observation date (`AssetPriceSeries.observation_dates`);
- every day a rate in the target currency can change (`FxRateResolver.rate_change_days()`: the steps of its rates and
  the bounds of its asked windows);
- every event date, and the day after `at_cost_until`;
- the day after each of those.

Every other day repeats the day before it, to the digit. An extra day costs a lookup and changes nothing; a missing
day would change figures silently, so `rate_days` and `observation_dates` must be every such day, not a sample. The
two valuation maps are read on these days: a `resolve()` and a conversion each. No lot is valued there.

---

## ✅ Which days are change days

`lot_change_days(*, days, market_prices, estimated_market_prices, at_cost_until, event_dates)` returns, ascending, the
days of `days` that are:

| Change day | What can change there |
|------------|-----------------------|
| The first and the last day | Every day then has a change day on or before it. The last is `history_dates[-1]`, the day `_lot_value_basis()` and `lot_history_end_date()` read |
| A day whose `market_prices` or `estimated_market_prices` entry differs from the previous day's in its exact representation (`Decimal.as_tuple()`) | The converted mark: a new observation, a mark that appears or disappears, a new `estimated` flag, a new rate. `Decimal("1.10")` is not `Decimal("1.1")`: it would print otherwise |
| `at_cost_until + 1` | The valuation at cost ends (see [Estimated-at-Cost Fallback](estimated-at-cost.md)), even when no mark changes that day — a first observation without a rate |
| Every date of `event_dates` | An input other than the mark (below) |
| The day after each of the above | A series that changes the day after its input (below) |

Only days of `days` count: an event after `actual_to` (a late transfer leg) or before `computed_from` adds nothing.

**Event dates.** `analysis_event_dates(*, transactions, engine_results, prefixes, withheld, average_cost_lines)` gathers
the dates on which an input other than the mark changes:

- the dates of the rows: the scope's (as read at its edge), the late transfer legs, the performance re-run's, the
  income and the FEE / TAX rows;
- from the engine result, and from the re-run's when `PERFORMANCE_HISTORY` re-runs the engine over every broker the
  user can see: the lot openings, the starts and ends of the fragments, the closures, the classified events;
- the dates of the cumulative income, fee and tax prefixes (`income_prefix_by_lot`, `fees_prefix_by_lot`,
  `taxes_prefix_by_lot`);
- the dates a pool becomes unknown from (`WithheldEconomics.income_from`, `fees_from`, `taxes_from`; see
  [Economic events and degraded pools](economics.md#degraded-economic-pools));
- the steps of the average-cost lines.

The rows and the engine give overlapping dates; both are read, so a date one of them derives on its own is never missed.

**The day after.** The TWRR's first value is on the day after the first NAV snapshot (`calculate_twrr_series()` has no
point on the first snapshot). A closed lot's price line stops on the day after its last closure
(`build_price_history()` emits up to the closure date). Without that day the step would carry the row before it. A day
that is a change day only as the day after another brings no day after of its own.

---

## 🪜 Steps {: #steps }

`history_steps(rows, *, key, change_days, range_start, range_end)` turns a builder's rows on the change days into steps
clipped to `[range_start, range_end]` (the service passes `range_start` and `actual_to`).

- Key by key, in the order of its first row, each row holds from its change day to the day before the next one.
- A change day with no row of that key, after its first, is a gap: the key has no value there.
- Consecutive rows of a key with the same figures, down to each `Decimal`'s exponent, are one step: the first row with
  its `through` widened (`model_copy(update={"date": …, "through": …})`).

A day of the window holds the row of the last change day on or before it, as a day-by-day answer would; a day before
the key's first change day has none. Each point holds from its `date` to its `through`, and the response's `range`
bounds them.

| `key` | Builders |
|-------|----------|
| `row.lot_id` | Value, return and price histories |
| `row.broker_id` | Broker WAC history |
| `None` (one line) | Market price, cumulative WAC and performance histories |

**Why the figures are the same, byte for byte.** Between two change days every input a builder reads is the same
`Decimal`, in the same representation, as on the last change day: the converted mark, the open fragments, the
closures' running sums, the prefixes, the withheld pools, the average-cost step, the at-cost flag.

- The series that accumulate do not move either: on such a day the TWRR multiplies by exactly `Decimal("1")` —
  `(x − x) / x` has exponent 0 — and the ROI adds a zero cash flow.
- The readers of `history_dates[-1]` (`_lot_value_basis()`, `lot_history_end_date()`) still see the last day, always a
  change day.

---

## 🔁 One rule with the engine {: #one-rule-with-the-engine }

The change days are the lots' application of the portfolio engine's rule «recompute whenever a term of the formula
changes» (see [The Days the Engine Recomputes](../../financial_math/recomputed_days.md#recomputed-days)). It is not the
same function: the engine and the native cash share `native_cash.change_days()`, the one home of «the day a rate
changes», which compares rates. The lots compare the converted marks themselves, in their exact representation,
because their output must stay byte-identical.

---

## 🧪 Tests of the change days {: #tests-of-the-change-days }

- `test_services/test_financial_math/test_lot_change_days.py` (`./dev.py test services financial-math`, pure): the
  contract of `lot_change_days()` and `history_steps()` (with `DayRange` and `price_candidate_days()`), and
  `last_day_without_observation()` against a day-by-day walk, in at most 34 `resolve()` calls over 20,000 days.
- `test_services/test_financial/test_lots_change_days_parity.py` (`./dev.py test services roi-fifo-utils`): the service
  against itself with every day a change day (`lot_change_days` replaced by «every day»). Same JSON, `generated_at`
  aside, on 13 books × their windows × their scopes, 178 cases. On the 1900 book: at most 400 calls of the two snapshot
  helpers, and one call of `lot_change_days()`.
- The rates read as steps have their own tests (see [FX Conversion](fx-conversion.md#tests-of-the-rates-read-as-steps)).
