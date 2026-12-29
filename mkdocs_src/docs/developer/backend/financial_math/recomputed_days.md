# 📅 The Days the Engine Recomputes {: #recomputed-days }

`DailyStateBuilder.build()` emits one `DailyPortfolioState` for every day of `[date_from, date_to]`, but it evaluates
only the **dirty** days. Every other day carries the previous
state: «recompute whenever a term of the formula changes».

```mermaid
flowchart LR
    Inputs["movements · rates<br/>quotes · splits"] --> Dirty["_collect_dirty_days()"]
    Dirty --> Walk["replay: jump from<br/>dirty day to dirty day"]
    Walk --> Segments["DailyStates<br/>one StateSegment per stretch"]
```

---

## 🔁 One Replay {: #one-replay }

The replay runs with the same rules every day, from the earliest movement (or `date_from`, when it is earlier) to
`date_to`. A movement dated before `date_from` moves the cash, the quantities, the cost pools, the capital and the
K/R/W pools like any other. The pool rules of a cash movement that reduces no position are one static method,
`_apply_pool_rule()`.

**Order inside a day.** The cash income (DIVIDEND, INTEREST) first, then the position additions, the reductions, and
the other cash movements. An income reinvested the same day — a broker's DRIP — thus reaches R before the BUY that
spends it, and the BUY draws on R, not on K. NAV, P&L and income do not depend on the order.

**A linked internal cash leg.** A linked-internal CASH_TRANSFER or FX_CONVERSION leg goes through `_move_linked_cash()`:

- the departure records its `(from R, amount)` split in `transfer_splits`, keyed by its transaction id;
- its arrival takes it up once, bringing back what the departure took from K and R;
- the gap between the two legs — a conversion's spread, the rate move while the cash travels, two brokers owned at
  different shares — is already in the engine's P&L, since no leg is an external flow: it is booked as a result (a
  gain to R, a loss out of R then K);
- an arrival whose departure is unknown arrives in K; one whose departure is on the same day is applied last on that
  day.

**Any other cash leg.** A CASH_TRANSFER or FX_CONVERSION leg whose partner is outside the scope
(`linked_external_inflow` / `linked_external_outflow`), or an orphan whose link was cleared or whose paired row is gone
(`normal`), is an external flow of the capital baseline. `_cash_transfer_pools()` moves its pools as that flow:

- an incoming leg through `_deposit_pools()`: it restores the withdrawn returns W into R first, the rest goes to K;
- an outgoing one through `_withdrawal_pools()`: K first, then R, which goes to W.

These are the two helpers a DEPOSIT and a WITHDRAWAL use. The leg never records or takes up a split in
`transfer_splits`, and the capital baseline, the NAV and the P&L do not change. The cash breakdown
(`cash_from_contributed_capital` / `cash_from_generated_returns`) and the BUY funding split of a broker-filtered view
follow the pools it moved.

A later `date_from` gets for its days exactly the states of the full replay.

---

## 🧹 Dirty Days {: #dirty-days }

`_collect_dirty_days()` lists them. A replayed day is dirty when it has:

- a cash movement, a transaction that moves a quantity, an external flow, or an internal flow between two brokers;
- a change in the rate of a foreign currency held as cash, its first rate included (`NativeCash.rate_change_days()`);
- a change from the day before in a rate the day reads to value it (`_valuation_rate_change_days()`): the rate of every
  non-report currency of the assets and of their quotes, which values the securities, held and in transit, and the
  exchange part of the [unrealized split](../transactions/wac/callers.md#unrealized-split); and, on the days of its transit,
  the rate of the departure currency of cash in transit. A rate that appears or disappears counts;
- the departure day of a transit, its last day in transit, or its arrival day;
- a market quote, even one equal to the previous close: the mark may have come from a trade the day before, and a new
  quote restarts the price's age;
- the first day a carried price turns stale: each observation day (a quote, or a transaction that moves a quantity)
  plus `STALE_PRICE_THRESHOLD_DAYS` + 1, since a price is stale when it is carried more than
  `STALE_PRICE_THRESHOLD_DAYS` days;
- a split;
- or it is the first replayed day, `date_from`, or `period_start` when a caller names one in the replay. The app names
  none: the start of the period on screen is a quiet day like the others, and carries the candle of the last computed
  day.

**An asset not yet held makes no day dirty.** Its quotes and the day its price turns stale count from its first
movement on (`first_movements`, which the engine passes to `DailyStateBuilder`): the P&L of a day, its candle included,
never depends on an asset bought later. The first movement's day is dirty anyway, and reads the price's age there.

!!! example "A crypto bought on a Monday"

    You hold a stock quoted on working days, and buy a crypto, quoted every day, on Monday. The Saturday and the
    Sunday before stay quiet and carry Friday's candle, as they would without the crypto.

A quiet day is never visited: the loop jumps straight to the next dirty day (`bisect.bisect_right()` over the sorted
dirty days; `date_from` is always one). The replay costs its dirty days, not its calendar days, before and after
`date_from`.

!!! warning "A new input that can change a day's value"

    When you add an input that can change a day's value — a rate, a price, a mark's source, an age — add its days to
    the dirty days, or show that the day cannot change.

`test_fx_only_days.py` (`test_services/test_financial/test_portfolio_engine/`, run by
`./dev.py test services roi-fifo-utils`) moves one term at a time on an otherwise quiet day, checks with its guards
that a day whose terms do not move keeps its values, and tests `change_days()` under both readings.

---

## 🧱 Segments {: #segments }

`PortfolioCalculationResult.daily_states` is a `DailyStates` (`models.py`): a read-only `Sequence` of one state a day,
held as `StateSegment`s.

| Field | Meaning |
|---|---|
| `start` | a computed day, with `state.date == start` |
| `end` | the last day it holds, included: the day before the next start, or `date_to` |
| `state` | the state of the whole stretch |

Inside a segment every field keeps its value except `date`, `external_cash_flow` (0) and `acquisition_funding` (None),
because every day on which another field can change is dirty.

- **Reading a day.** Indexing, slicing and iteration build a quiet day when it is read (`StateSegment.state_on()`:
  `dataclasses.replace()`, its containers copied). The output is the one a day-by-day walk gives, while memory grows
  with the computed days only.
- **Reading values.** A reader that needs the values, not one object a day, asks one day (`state_on()`,
  `state_as_of()`) or walks `iter_segments(date_from, date_to)` (segments clipped to the window).
- **Who reads segments.** `period.state_as_of()`, the data-quality report's incomplete-NAV days,
  `_engine_missing_fx_pairs()`, and the derived views. The views find their windows by date arithmetic and read day by
  day from their segment's state (`DerivedViewsBuilder._window()`, `window_range()` and `_change_rows()`), the day's
  date taken from the walk, never from the state.
- Nobody mutates a state or its containers after the build.

!!! example "A deposit typed with the year 1500"

    On a copy of the test database with one deposit dated in 1500, a day-by-day list would hold 192 413 states and
    686 MB. The segments hold 397 states and 5 MB.

---

## 🕰️ No Date Floor {: #no-date-floor }

A movement stored in 1500, or in year 1, is replayed exactly, on its own date and in its own order, and the states
start on its day. When the requested `date_from` is later than a movement, the replay starts at the
movement and crosses the years between from dirty day to dirty day. Nothing is moved or dropped, so there is nothing to
warn about.

The cost of such a row stays small because nothing walks the calendar: rates are read as steps, rate calendars hold
only the candidate days, and a calendar never asks for the day before `date.min` (there a rate counts as a change, as
on a calendar's first day).

---

## 💱 The Day a Rate Changes {: #rate-change-days }

Both rate rules take their days from one pure function, the one home of «the day a rate changes»:
`change_days.change_days(read, currencies, days)`. It returns the days of the calendar `days`, in its order, on which
`read(currency, day)` gives one of `currencies` another rate than on the calendar's previous day; a rate on the
calendar's first day counts. The caller chooses the reading and the calendar.

| Reader | Reading | Calendar |
|---|---|---|
| Native cash | the last rate known on or before the day | its rate points |
| Engine (`_read_rate()`) | the rate `fx_rate_map` holds for that exact day | the replayed days (the days of the transit, for cash in transit), each compared with the day before; only their candidate days are listed (`_reading_calendar()`) |

**The engine's calendars** start at the replay's start, and each holds only the candidate days: the steps and window
bounds of the rates, each with the day before it, from `change_days.reading_change_days()`, never every day since.

**The engine's reads.** `_read_rate()` reads only the map, which `_preload_fx_rates()` already answers for these
currencies on every day of `[date_from, date_to]`, and for cash in transit on every day of its transit, from the
interval's own start. The rule asks the FX service for nothing more. A day replayed before a later `date_from` may find
no rate there, and its state is not emitted.

**The shared day rules.** `change_days.py` holds the day rules every daily series shares
([Package Map](package_map.md#package-map)). `reading_change_days(rates, source, destination)` reads an
`AskedDayRates`' steps and window bounds or, on a plain map built by hand in tests, each key's day and the day after.

The engine's `_reading_calendar()` and the lots' `FxRateResolver.rate_change_days()` take their candidate days from
`reading_change_days()`; `lots/change_days.py` (`lot_change_days()`, `price_candidate_days()`) adds the day after with
`with_next_days()`. The unions stay with their domain: the engine's dirty days are `_collect_dirty_days()`, which
compares rates, and the lots' change days compare the converted price in its exact representation, so that their
series stay byte-identical.
