# 📈 Returns and Price Changes

`returns.py` holds the returns of the app and the change of a price or rate over a period. The formulas are in the
theory pages ([Deep Pages](index.md#deep-pages)); this page says which function holds which rule.

---

## 💰 The Dashboard's Return Rules {: #dashboard-return-rules }

The card and the line of each Dashboard return follow one rule: the line's last point is the card.

| Return | Rule (card and line) | Bare function, without the rule |
|---|---|---|
| MWRR | `period_mwrr()`, `period_mwrr_series()` | `calculate_mwrr()`, `calculate_mwrr_series()` |
| TWRR | `period_twrr()`, `period_twrr_series()` | `calculate_twrr()`, `calculate_twrr_series()` |
| Simple ROI | `period_simple_roi()`, `calculate_simple_roi_series()`, on the flows of `period_roi_cash_flows()` | `calculate_simple_roi()` |

### 📐 MWRR {: #mwrr-rule }

**The rule.** No rate when the value is zero or less, or when the net invested capital up to that day is zero or
less. The net invested capital is the first snapshot's value plus the flows after it.

**A portfolio emptied to exactly 0** has a rate where its TWRR has one (`_stands_emptied()`, the one reading of the TWRR
and the MWRR): the rate solved on that day, on every day until its value moves again. The capital that must be
positive is then all the money that came in, as for the ROI.

**The days of the cumulative rate** (`PeriodMWRRPoint.days`) are counted here, once for the card and the line. The days at
rest are left out: from the emptying until the portfolio is worth something again, a debt in between included. They count
again from the day after, when the TWRR has a base to compound on. A value that comes back without a deposit, a late
dividend, leaves the rate where it is for that day.

**A period that opens from zero** opens at `opening_value`: that day's close less its `purchase_gain`
(`DerivedViewsBuilder.opening_value_from_zero()`), so the card and the line count the first day as the TWRR does. No rate when
it is zero or less.

**The solve.** Every point of `calculate_mwrr_series()` is the single solve ending on its snapshot, from one starting
guess. The series gives each point that rate bit for bit, and is faster on long histories:

- when the cold Newton step from the starting guess fails, the series skips the grid scan only where its answer is
  known. The previous point's rate, by Newton, points at the one true root (one sign change in the flows, Descartes'
  rule), and the answer is the scan's own Brent call on that grid interval (`_mwrr_solve`, `_bracketed_xirr_at`);
- everywhere else the scan runs.

**What counts as a root.** A rate is returned only when it solves the equation:

- its NPV is within 1e-7 of the flows' size (`_is_xirr_root`, the test of Newton's answer);
- or, for a root the bracketing found, the NPV changes sign within ±1e-9 of it (`_is_bracketed_xirr_root`). This keeps
  the true root of an ill-conditioned NPV, whose terms are far larger than the flows and cancel at the root.

**Signs and underflow.**

- A sign change is read from the two signs, never from their product, which underflows to 0.0 when both NPVs are tiny.
- A sign is trusted only above the NPV's rounding noise where its terms underflow (`_npv_noise_floor`,
  `_opposite_signs`).
- A grid point whose NPV is exactly 0.0 counts as a root only where the NPV changes sign around it
  (`_changes_sign_at`, in the scan and in `_bracketed_xirr_at`). A genuine rate of exactly 0 still changes sign and
  counts.
- Flows that are all zero have no rate (`_all_flows_zero`, in `_solve_xirr` and `_newton_xirr`): the NPV is zero at
  every rate, and Newton would answer its own starting point, 0.1.

!!! example "Two periods with no rate («—»)"

    - A period opens at 0 and its flows lie decades later (a deposit typed in 1900): at the top of the grid every term
      underflows to 0.0, and that point solves nothing.
    - A period opens at 0 and its only deposit falls on its last day: the deposit joins the final value, every flow is
      zero, and Newton would answer «10 %».

### ⏱️ TWRR {: #twrr-rule }

`period_twrr_series()` rounds the points of `calculate_twrr_period_series()`, with `None` (`PeriodTWRRPoint.twrr`) where there
is no return to show.
What a value of exactly zero shows depends on how it got there:

| The value goes to zero | The Dashboard | `perimeter_returns()` |
|---|---|---|
| Everything taken out (`emptied_with_a_return()`) | the return up to that day, still until money comes back | `MEASURED` that day, `EMPTY` after it |
| Everything lost, that day or before | `None` | `EMPTY` |
| A debt paid back, or a period that opens on nothing | `None` | `EMPTY` |

- `emptied_with_a_return()` is the one test both read. It is on the unrounded returns, and on exactly 0: below zero there
  is never a return.
- The MWRR has none at zero either way ([its rule](#mwrr-rule)).
- The chain keeps compounding through every point (from 0 without new money it returns 0), so after a refill the line
  goes on from where it stood.
- `period_twrr()` is the series' last point, the card.
- The series is empty without two snapshots or without flows.

**A day with new money and purchases.** `_sub_period_return()` holds the one formula of a sub-period, for the Dashboard
and the risk page ([the theory](../../../financial-theory/technical-analysis/performance-metrics/portfolio-engine/twrr.md#new-money-day)).

- Each snapshot carries `NAVSnapshot.purchase_gain`: what the day's purchases gained by the close, minus the day's
  costs linked to them, to a deposit or to nothing and the slip of its conversions. The replay computes it
  (`portfolio/purchase_gain.py`, `DailyPortfolioState.purchase_gain`).
- It counts only with a net inflow. Without one, or with a gain of 0, the plain expression runs unchanged.
- Units bought and sold the same day count at the sale's price. An asset valued at its cost has a gain of 0. A purchase
  that closes a short leaves its units out. Units sold short that day count the other way round, as what they brought in
  less their value at the close, whether a sale or an adjustment opened the short. A transfer
  opens it at the value of the day, as capital: no gain.
- A charge linked to a sale, an income or a withdrawal follows it: outside the gain, unless the units sold were bought that day.
- A sub-period that starts from exactly 0 with a net inflow has the second half alone. `opens_from_zero`
  (`DerivedViewsBuilder.opens_from_zero()`) says it of the period's first snapshot, which then has a point of its own.
- A sub-period that starts below 0 returns 0.

### 🧭 The Series of a Perimeter {: #perimeter-returns }

`perimeter_returns(result, slice_asset_ids=…, date_from=…, date_to=…)` (`portfolio/perimeter_returns.py`) gives the
daily returns of the whole portfolio, of a broker, or of a **slice**: some of its assets. The historical risk reads it.

```mermaid
flowchart LR
    R[One engine run] --> S[Daily states]
    R --> M[position_days<br/>money of each asset]
    S --> P[perimeter_returns]
    M --> P
    P --> K[Risk, historical mode]
```

- The formula is the TWRR's, unrounded. For a whole scope the points are the report's before rounding.
- The run replays from the first movement, so a series may start before the requested period at no extra cost.
- The result is in steps: `date` … `through`, with the return of `date` and the cumulative one.
- The first step holds the level the series starts from, 0. When that day starts from zero with money put in,
  `opens_from_zero` is true and the level 0 is that of the day before.

**What a slice counts.** A slice has no cash, so a purchase is money that comes in from outside
(`portfolio/position_money.py`).

| Movement | In the slice |
|---|---|
| Purchase, sale | money in, money out |
| Dividend, interest | money out: it is the slice's gain |
| Fee or tax with an asset, its own or that of the movement it is linked to | money in that leaves no value; in `purchase_gain` too when the portfolio counts it there |
| Fee with no asset, slip of a conversion | nothing |
| Reward, split, units removed | no money |
| Units added with a cost, transfer with the outside | the value the capital counts them at |
| Units in transit between two brokers of the scope | they stay in the slice |

So a slice of every asset is not the portfolio, unless that one holds no cash and pays no cost without an asset.

!!! example "A dividend"

    A slice is worth 1,000 EUR. A share pays 20 EUR and falls by as much. The day returns
    (980 + 20 − 1,000) / 1,000 = **0 %**.

**The state of a step.**

| `PerimeterState` | When | Return |
|---|---|---|
| `MEASURED` | worth more than zero, every part with a value; or the day everything was taken out, a step of its own with `emptied` | yes |
| `EMPTY` | worth zero or less | none |
| `UNKNOWN` | a slice only: an asset held without a value at one broker at least, or a short position open (a debt is not a slice of what is owned) | none |

- The first day after unknown ones counts the whole stretch. Money put in during it counts as at stake from its start.
- A movement whose money has no exchange rate leaves the slice `UNKNOWN` from that day on.
- A whole scope is never `UNKNOWN`: an asset without a value counts zero, and the data-quality report names it.

### 💶 The Simple ROI's Capital {: #roi-cash-flows }

`period_roi_cash_flows(nav_snapshots, cash_flows, date_from)` gives the flows the period's simple ROI counts its
capital from, card and line alike: the period's flows (`rebase_to_period()`).

The one exception is a `date_from` before every snapshot. There the rebase would leave out the first day's flows —
they are inside the first NAV, which the TWRR and the MWRR start from — and the ROI would see no capital. That period
holds the whole history, so its capital is every flow, as with no `date_from`.

Two functions turn those flows into the capital the gain is divided by:

| Portfolio | Capital |
|---|---|
| Never down to 0 in the period | `net_invested_capital()`: deposits minus withdrawals, never below zero |
| Down to exactly 0 from above it, from that day to the end of the period | `closed_investment_capital()`: all the money that came in |

- Money that comes back later is added to what came in, so the ROI does not jump on the day of the deposit.
- The summary's `total_gain_loss_percent` reads `closed_investment_capital()` too, on the whole history. After such a day
  it is therefore not `total_gain_loss / total_invested`, since `total_invested` stays the net of the deposits.
- Money taken out and money lost close the investment alike. The TWRR and the MWRR tell the two apart
  (`emptied_with_a_return()`), because they need a return for that day.
- A day whose value is not known (`NAVSnapshot.is_known`) closes nothing, even when what is known of it is 0.

### ❔ A Day Whose Value Is Not Known {: #unknown-days }

A day is an **observation** when its value is known, or when the part of it that is known is above zero
(`is_observation()`). The TWRR and the MWRR read the observations only (`observations()`):

- A day that is not one answers None. The TWRR chains the last observation to the next.
- Money taken out in between leaves on the next observation. Money put in counts as at stake for the whole stretch.
- A period that starts on such days is measured from its first observation.
- The first known day at exactly zero is the day the portfolio was emptied.
- The days of the MWRR stop on the last movement of money, even when that day is one of the unknown ones: 1 000 € in, 1 050 €
  out on day 10 and a first known value, 0, on day 40 are +5 % over 10 days.

`perimeter_returns()` reads the same rule for the whole portfolio, a broker and a slice. A slice with any part unknown is
not known at all: its known part never counts.

`DerivedViewsBuilder.build_roi_cash_flows()` calls it on the period's inputs, and reads the whole history's when
`date_from` falls before the first state.

---

## 📉 Return Series for Risk and Signals {: #series-returns }

`float_price_return()` and `observed_annualization()` serve the float return series that the risk and signal
statistics read. `market_series.py`, which prepares those series, takes both from here and keeps no return or
annualization formula of its own.

- `float_price_return(start, end)` is `price_return()` as a float. It raises `ValueError` on a missing price or a zero
  start: a series never carries an unavailable return. On two floats it is `end / start - 1` bit for bit: the
  drawdowns, rallies and replayed wealth of `risk/metrics.py` read it too.
- `observed_annualization(n_observations, baseline_date, final_date)` returns the series' calendar span and its
  [observed annualization factor](../../../financial-theory/technical-analysis/risk-metrics/observed-annualization.md#formula),
  observations × 365 / days. An empty series gives `(0, None)`; a span of zero days or less raises `ValueError`.
- A caller that can meet a zero-day span picks its own fallback before calling: `portfolio_twrr_returns()`
  (`risk/results.py`) leaves the factor `None`, the `comparison` analytic takes the context's factor.
- `observations_per_year(n_observations, calendar_days)` is the formula itself. `observed_annualization()` computes
  with it, and the validators of `schemas/risk/` check a factor against it.

The schema import is the one kind a schema may make from the layer: a pure function, never a service (rule 8 of
`.claude/rules/financial-math.md`).

---

## 📅 Fixed-Period Changes {: #fixed-period-changes }

`fixed_period_dates()` and `fixed_period_changes()` hold the change of a price or rate over the fixed periods of the
Assets and FX tables. `FIXED_PERIODS` lists their keys and calendar days, in display order:

| Key | 1D | 1W | 1M | 3M | 6M | 1Y | 2Y | 3Y | 5Y |
|---|---|---|---|---|---|---|---|---|---|
| Days | 1 | 7 | 30 | 91 | 182 | 365 | 730 | 1095 | 1825 |

1. `fixed_period_dates(as_of)` names the days to value: `as_of`, then `as_of − days` for each period.
2. The caller values those days: the last stored price on or before each
   ([`POST /assets/prices/period-changes`](../assets/architecture/period-changes.md#fixed-period-changes)), or the rate
   `convert_bulk()` gives on it ([`POST /fx/currencies/period-changes`](../fx/architecture/period-changes.md#fixed-period-changes)).
3. `fixed_period_changes(values, as_of)` gives each period both orientations, as fractions: `change_ratio`,
   `value(as_of) / value(as_of − days) − 1`, and `inverse_change_ratio`, `value(as_of − days) / value(as_of) − 1`, the
   change of the inverted quote.

Each period is `range_change()` (below) between the two values, with the same edge cases.

### 📏 The Change over a Whole Range {: #range-change }

`range_change(reference, anchor)` holds the change of a price or rate over the whole range a page shows, from its
first point to its last: the whole-range Δ of the Assets cards and the Δ Abs / Δ % of the FX pages. The browser does
not compute them: it reads the endpoints' `range_change` (`assetRangeDelta()` and `fxRangeDeltas()` in
`frontend/src/lib/utils/rangeChange.ts`).

It returns a frozen `RangeChange` of unrounded Decimals:

| Field | Formula |
|---|---|
| `change_abs` | `anchor − reference` |
| `change_ratio` | `anchor / reference − 1` |
| `inverse_change_abs` | `1 / anchor − 1 / reference` (the quote read the other way round) |
| `inverse_change_ratio` | `reference / anchor − 1` |

- **All four None** when either value is missing, the reference ≤ 0 or the anchor < 0.
- **An anchor of exactly 0** over a positive reference is a price written down to nothing (a defaulted loan, a
  delisted share): `change_abs` is −reference, `change_ratio` −1 (−100 %), and the inverse fields stay None. The
  period columns show −100 % too. An FX pair never meets it: `convert_bulk()` skips a stored rate of 0.

**Where the ends come from.** The two period-change endpoints value the ends for an item that sends a `range_start`:

- the anchor is the value on `as_of`, as for the periods;
- the reference is the value on `range_start` (backward-filled), or, when there is none on or before it, the first
  value inside the range — the first point of the page's series.

The asset detail page reads it from `POST /assets/prices/period-changes` for its stored series, and from
`POST /assets/prices/current?range_start=…` for a page whose range ends on a live quote: that call applies the same
function with the current price, live or stored, as the anchor
([Current Quotes and Today's OHLC](../assets/architecture/current-quotes.md#current-quotes-range-change)).

!!! example "A share written down to nothing"

    A share quoted 50.00 on the range's first day and 0 on its last: `change_abs` −50.00, `change_ratio` −1 (−100 %),
    both inverse fields None.
