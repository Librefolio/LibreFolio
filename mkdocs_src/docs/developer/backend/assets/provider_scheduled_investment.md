# 📅 Scheduled Investment Provider (`scheduled_investment`)

A synthetic, deterministic provider: it computes an asset's value from a predefined interest schedule. It makes **no
external calls** and needs **no DB access** to compute. It is one of the [Asset Providers](system_providers.md).

📖 **User Guide**: [Scheduled Investment — User Manual](../../../user/assets/providers/scheduled-investment.md)

---

## ⚙️ Configuration Schema

The asset's value comes entirely from `provider_params`, which follow the `FAScheduledInvestmentSchedule` schema:

| Field | Type | Required | Description |
|---|---|---|---|
| `initial_value` | `Currency` | ✅ | Principal / face value (e.g., `{"code": "EUR", "amount": 10000}`) |
| `interest_type` | `SIMPLE \| COMPOUND` | — | Global interest method (default: `SIMPLE`) |
| `day_count` | `ACT/365 \| ACT/360 \| ACT/ACT \| 30/360` | — | Day count convention (default: `ACT/365`) |
| `schedule` | `FAInterestRatePeriod[]` | ✅ | List of interest rate periods (non-overlapping, contiguous) |
| `late_interest` | `FALateInterestConfig` | — | Optional penalty rate after maturity |
| `asset_events` | `FAAssetEventPoint[]` | — | Manually defined asset events |

The `ScheduledInvestmentEditor` shows these fields with the labels below:

| Editor | Field |
|---|---|
| **Initial Value** / **Currency**, **Interest Type**, **Day Count** | the top-level fields |
| **Period**, **Rate %** (`annual_rate` × 100), **Frequency**, **Generate Coupon** | one period row: dates, rate, `maturation_frequency`, `generate_interest` |
| **⚡ Late Interest** switch, Simple/Compound select | adds the late row; its Period cell sets the grace days |
| **Add Event** (**Interest**, **Price Adjustment**, **Maturity Settlement**) | `asset_events` |

---

## 📊 Interest Rate Period (`FAInterestRatePeriod`)

| Field | Type | Default | Description |
|---|---|---|---|
| `start_date` | `date` | — | Period start (inclusive) |
| `end_date` | `date` | — | Period end (inclusive) |
| `annual_rate` | `Decimal` | — | Annual rate as decimal (e.g., `0.05` for 5%) |
| `maturation_frequency` | `MaturationFrequency` | `DAILY` | Emission granularity: DAILY, WEEKLY, MONTHLY, QUARTERLY, SEMIANNUAL, ANNUAL |
| `generate_interest` | `bool` | `false` | Auto-generate INTEREST events at each maturation date |

### 🚧 Bounds {: #bounds }

The schedule is walked day by day ([the accrual walk](#accrual-walk)), so its span sets a computation's work and
memory. The schema (`backend/app/schemas/assets/scheduled_investment.py`) refuses a schedule outside these limits:

| Limit | Value | Checked in |
|---|---|---|
| Every period's `start_date` and `end_date` | 1900-01-01 … 2200-12-31 (`SCHEDULE_MIN_DATE`, `SCHEDULE_MAX_DATE`) | `FAInterestRatePeriod.validate_date_bounds` |
| Span, from the first period's start to the last period's end | at most 36 525 days, 100 years (`SCHEDULE_MAX_SPAN_DAYS`) | `FAScheduledInvestmentSchedule.validate_schedule_continuity` |
| Number of periods | at most 1 200 (`SCHEDULE_MAX_PERIODS`) | `FAScheduledInvestmentSchedule.validate_schedule_continuity` |
| Manual events (`asset_events`) | at most 10 000 (`SCHEDULE_MAX_EVENTS`) | the field's `max_length` |
| Late interest `grace_period_days` | 0 … 36 525 (`LATE_INTEREST_MAX_GRACE_DAYS`) | `FALateInterestConfig.validate_grace_period` |

100 years cover any dated security and the model of a perpetual; dates outside 1900–2200 are not a live security's.

**Where a violation surfaces.** The `ValueError` reaches `validate_params()`, which raises `AssetSourceError` with
`error_code="INVALID_PARAMS"`. The provider probe (**Test Configuration**, a dry run) reports it on its current-price
and history operations. A sync fails the asset before any computation, with *Invalid provider params*: `refresh.py`
validates the parameters first.

The plugin adds two limits of its own: late interest is valued up to `SCHEDULE_MAX_DATE` at most (see
[Late Interest](#late-interest)), and a large result is never cached (see [Caching & Invalidation](#caching)).

!!! info "Why the bounds"

    Without them, a dry-run probe of a DAILY schedule from year 1 to year 9999 walks millions of days, in provider
    threads the probe's 15 s timeout does not stop, and caches about 0.7 GB. Any signed-in user can run a probe, and the
    same schedule saved on a shared asset blocks its sync too.

**Tests:**

- `./dev.py test schemas scheduled-investment-bounds`: each limit, its boundary value, `validate_params()` →
  `INVALID_PARAMS`.
- `./dev.py test services scheduled-investment-cost-bounds`: the COMPOUND late closed form against a day-by-day walk,
  each late history point equal to the value on its date whatever the read window, a late-history cost linear in its
  days, the cache cap, the late horizon, the late settlement.

---

## 📐 Calculation Engine

**Price formula**:

```text
price(d) = initial_value + accrued_interest - Σ(INTEREST events) + Σ(PRICE_ADJUSTMENT events)
```

The three terms run from the first period's start, or from the last auto-coupon, which resets them; the events in the
formula are the manual ones.

- **SIMPLE**: `I = P₀ × r × Δt` — interest always on the initial principal.
- **COMPOUND**: `I_day = (P₀ + accrued_interest) × r × Δt` — interest on the principal plus the interest accrued so
  far; the manual events do not enter the base.

**Emission.** Price points are emitted only at maturation dates, as `maturation_frequency` sets them, not every day.
The start and end dates of each period always produce a point. A maturation date's point is the day's value before its
coupon.

**History range.** `get_history_value(start_date, end_date)` returns the points and events dated in the range. A start
before the schedule's first value adds an `initial_value` anchor point on that start.

**`start_date="min"`** (`AssetHistoryStartDate`, «from the earliest available point») is the earliest of the
schedule's first value date and its first manual event's date, or `end_date` with neither. The history is the one an
explicit start on that date returns, so a manual event before the schedule's start brings the anchor on its date.

The refresh asks for `"min"` on an asset's first sync, when it has no stored price yet. Test:
`./dev.py test services scheduled-investment-min-start`.

### 👣 The Accrual Walk {: #accrual-walk }

One generator, `_accrual_days(schedule, until)`, walks the schedule day by day from the first period's start to
`until`; every value of the scheduled range comes from it. Each day, in this order:

1. **Interest**: the day's interest at the rate of the period that covers the day, on the base of the interest type
   above. `calculate_simple_interest(base, annual_rate, Δt)`, with `Δt = calculate_day_count_fraction(day − 1, day,
   day_count)`, both from `financial_math/interest.py`. No interest on the first day, nor on a day no period covers.
2. **Manual events** of the day: an INTEREST lowers the value, a PRICE_ADJUSTMENT moves it by its signed amount.
3. **Value**: `initial_value + accrued interest + manual adjustments`, yielded as an `_AccrualDay` with the day's
   coupon, if any.
4. **Auto-coupon**: on a maturation date of a `generate_interest` period, when the value is above `initial_value`, the
   coupon pays everything above it. The accrual restarts from `initial_value` the next day.

So the value of a maturation date is the one before its coupon: the peak the chart shows on the day the coupon is paid.
Emitted after the reset, a `generate_interest` + DAILY schedule would draw a flat `initial_value` line.

Two readers share the walk, so they cannot disagree:

```mermaid
flowchart LR
    H[get_history_value] --> G[_generate_schedule_values]
    C[get_current_value] --> V[_compute_value_at]
    G --> W[_accrual_days]
    V --> W
    H -- after maturity --> L[_compute_late_interest_value]
    C -- after maturity --> L
```

- `_generate_schedule_values()` walks to the last period's end, keeps the value of every maturation date and turns
  each coupon into an INTEREST event. Its result is cached (see [Caching & Invalidation](#caching)).
- `_compute_value_at(schedule, target_date)` walks to `target_date` and returns that day's value, pre-coupon on a
  maturation date. `get_current_value()` calls it between two maturation dates, where the last cached point would miss
  the days since, or be the pre-coupon peak after a coupon.

**Golden test.** `backend/test_scripts/test_services/test_synthetic_yield.py` pins, digit for digit, what
`_generate_schedule_values()`, `_compute_value_at()` and `_compute_late_interest_value()` return on 33 schedules: four
shapes under the four day counts and both interest types, plus the empty schedule. The expected numbers are in
`backend/test_scripts/fixtures/scheduled_investment/accrual_golden.json`.

```bash
# Host terminal, repository root
./dev.py test services synthetic-yield accrual_golden
# Regenerate only for a reviewed, intended change of the numbers
LIBREFOLIO_TEST_REGEN_SI_ACCRUAL_GOLDEN=1 ./dev.py test services synthetic-yield accrual_golden
```

### 🔧 Internal State Variables

The walk tracks these variables per day. They are not persisted: they exist only during the computation.

| Variable | Description | Reset behavior |
|---|---|---|
| `total_interest` | Cumulative accrued interest since last coupon/start | Reset to 0 after an auto-coupon |
| `event_adjustment` | Net sum of the manual events since last coupon/start: − INTEREST, + PRICE_ADJUSTMENT | Reset to 0 after an auto-coupon |
| `value` | `initial_value + total_interest + event_adjustment` | Computed per day; yielded in an `_AccrualDay` (`day`, `value`, `is_maturation`, `coupon`) |

---

## 🔄 Auto-Generated Events (`generate_interest`)

With `generate_interest = True` on a period, step 4 of [the accrual walk](#accrual-walk) pays a coupon at each
maturation date where the value is above `initial_value`. It becomes a **💵 INTEREST event** dated that day, worth
`current_value - initial_value`: the accrued interest plus the manual adjustments since the last coupon. The running
value goes back to the principal; with no gain, no coupon is paid and nothing resets.

### 🏁 `MATURITY_SETTLEMENT` Event

Auto-generated when:

- the last schedule period has `generate_interest = True` **and** no `late_interest` is configured;
- **or** `late_interest` has `generate_interest = True` (settlement at the last late maturation date).

Without late interest, the settlement is worth what the last day leaves after its coupon. That is the principal when
the final coupon is paid that day, as the INTEREST event of the same date, or the day's value when no coupon is paid.
`values[last_end]`, the chart's last point, stays the pre-coupon peak. The settlement does not read it, so the final
coupon is not counted twice (`_generate_schedule_values` in `plugin.py`).

After settlement the engine is off: `get_current_value()` returns the settlement value for all later dates.

See [Asset Events](events/index.md) for the full event type reference.

---

## ⏰ Late Interest (`FALateInterestConfig`) {: #late-interest }

Applied after the asset's maturity date (the last period's `end_date`):

| Field | Type | Default | Description |
|---|---|---|---|
| `annual_rate` | `Decimal` | — | Annual late interest rate |
| `grace_period_days` | `int` | `0` | Days after maturity before late interest starts |
| `interest_type` | `SIMPLE \| COMPOUND` | `COMPOUND` | Late interest compounds by default (penalties grow) |
| `maturation_frequency` | `MaturationFrequency` | `DAILY` | Emission frequency for late period |
| `generate_interest` | `bool` | `false` | Auto-generate INTEREST + MATURITY_SETTLEMENT events |

During the grace period, from the day after maturity through `maturity + grace_period_days`, interest keeps accruing at
the **last schedule period's** `annual_rate`. After it, the late `annual_rate` applies. Both segments start from the
value at maturity and use the late `interest_type` and the global `day_count` (`_compute_late_interest_value`).

### 🧮 Closed form per date {: #late-closed-form }

Both interest types are closed-form, one segment per rate. With `m` the maturity date, `V_m` the value on it,
`g = m + grace_period_days` and `Δt` from `calculate_day_count_fraction()`:

- **SIMPLE**: `V(t) = V_m + P₀ × r_last × Δt(m, min(t, g)) + P₀ × r_late × Δt(g, t)`, the last term only once `t > g`.
- **COMPOUND**: `V(t) = V_m × compound_growth(m, min(t, g), r_last) × compound_growth(g, t, r_late)`
  (`_late_compound_growth`).

`compound_growth(a, b, r)`, from `financial_math/interest.py`, is `Π (1 + r × Δt(d − 1, d))` over the days `d` in
`(a, b]`, and 1 for an empty or reversed span. It is the daily step `V += V × r × Δt` in closed form, at a cost that
does not grow with the span (see [Technical Notes](#technical-notes)). Its memo computes the grace-period factor once
for every date after the grace period.

A date therefore costs the same however far it is from maturity, and a history costs in proportion to the dates it
values. The closed form is also more exact than rounding at every step: it differs from a day-by-day walk only in the
last digits of the 28-digit `Decimal`, far below the 15 significant digits a stored price keeps.

### 📏 One value per date

Every reader values a late date with `_compute_late_interest_value()`:

- `get_history_value()` builds the late maturation grid, from the day after maturity to the end of the late range. It
  values only the dates of the requested range plus the last date of the grid (`_late_interest_values`), SIMPLE and
  COMPOUND alike.
- `get_current_value()` values today's date.
- With `generate_interest`, the late MATURITY_SETTLEMENT is dated on the last date of the grid and carries that date's
  late price, the value the chart draws on it.

So a day has the same digits in the history, the current value and the settlement, whatever window it is read in.

**Horizon.** Late interest is valued up to `SCHEDULE_MAX_DATE` (2200-12-31) at most: `get_history_value()` ends the
late range, and its grid, at `min(end_date, SCHEDULE_MAX_DATE)`. A schedule with late interest that matures on that very
day emits nothing after maturity; the flat line drawn after the maturity of a schedule without late interest does not
apply.

---

## ⚡ Caching & Invalidation {: #caching }

The engine caches the full schedule computation as a `tuple[dict, list[FAAssetEventPoint]]` in a module-level TTL
cache: `get_ttl_cache("scheduled_investment")`, 256 entries, 48 h TTL, in memory and per process. It survives across
sync calls and is cleared on server restart.

- **Key**: MD5 of the canonical JSON of the validated schedule (`_cache_key`), so new `provider_params` miss it.
- **Hit**: `get_history_value()` slices the pre-computed dict to the requested range, O(1) per point.
- **Miss**: full recomputation from `initial_value` through all periods; deterministic, no I/O.
- **Size cap**: a result over 3 660 points (`_CACHE_MAX_POINTS`, ten years of DAILY points, about 1 MB) is never
  stored and is computed again on every call. The 256 entries stay bounded by about 256 MB (see [Bounds](#bounds)).

**Stored data.** Saving new `provider_params`, or another provider, deletes the asset's prices and the events the plan
generated (`bulk_assign_providers()` in `provider_management.py`). With new parameters the next sync regenerates them;
the asset form starts one after the save.

The change is refused, with nothing written, while a `SPLIT` the plan generated has linked incoming adjustments without
a purchase cost. Such a split is listed in `asset_events` and comes through the API, since the editor offers none. See
[Parametric Provider Change](events/provider_change.md#parametric-provider-change).

### ⏱️ Measured times {: #measured-times }

Rounded, one process at nice 10, on a loaded machine: indicative, not a benchmark.

| Schedule | Time |
|---|---|
| Typical: 5 years, MONTHLY | ~13 ms the first time, then ~0 ms from the cache |
| The bounds' worst case: 100 years, DAILY, SIMPLE or COMPOUND (over the cap, never cached) | ~130 ms for the current value, ~250 ms for the full history |
| Matured in 1900, DAILY COMPOUND late interest: a 7-day history | ~40–130 ms |
| The same, full history to 2200-12-31 (≈ 110 000 points) | ~1.9 s under ACT/365, ~2.9 s under ACT/ACT, ~3.9 s under 30/360, within the 55 s timeout of the sync's history call |
| The same, current value | ~1–2 ms |
| A DAILY schedule from year 1 to year 9999 | refused in < 1 ms (`INVALID_PARAMS`) |

---

## 📋 Use Cases

- **P2P/Crowdfunding Loans**: a loan with a fixed interest rate and periodic coupon payouts.
- **Fixed-Rate Bonds**: bond value including accrued interest and coupon payments.
- **Any asset with predictable, deterministic cash flows**.

### 📐 Example

!!! example "A P2P loan with monthly coupons"

    A loan of €10,000 at 5% simple annual interest (ACT/365), one period from 1 January, monthly coupons
    (`generate_interest: true`). Maturation dates fall on the start date and then every month after it.

    - **1 January → 1 February**: the value grows from €10,000 to ≈ €10,042.47 (31 days × 10,000 × 5% / 365).
    - **1 February**: the price point is ≈ €10,042.47; a 💵 INTEREST event of ≈ €42.47 pays everything above the
      principal, and the value restarts from €10,000 on 2 February.
    - **Maturity**: a 🏁 MATURITY_SETTLEMENT event, and the engine stops.

---

## 🔧 Technical Notes {: #technical-notes }

- **Interest math in the financial math layer.** `calculate_day_count_fraction()` and `calculate_simple_interest()` live
  in `backend/app/services/financial_math/interest.py`, and the plugin imports them. The day count implements ACT/365,
  ACT/360, ACT/ACT and 30/360 through three helpers. The [layer guard](../financial_math/guards_and_tests.md#layer-guard)
  fails if one of these primitives is defined anywhere else in `backend/app`.
- **ACT/ACT is ISDA**: a span is cut at each 1 January it crosses, each piece over its own year's length, the pieces
  summed in calendar order.
- **`_compute_maturation_dates()`** stays in `scheduled_investment/plugin.py`: it reads the domain's
  `MaturationFrequency`.
- **`compound_growth()`**, also in `interest.py`, is the closed form of daily compounding that COMPOUND late interest
  uses. Its cost does not grow with the span:
    - ACT/365 and ACT/360: one power;
    - ACT/ACT: the first year's days, one power for the whole common years and one for the whole leap years in
      between, then the last year's days;
    - 30/360: one power per step size (0, 1, 2 or 3 days over 360). The step counts are differences of closed-form
      counts up to each date: a whole year has 7 steps of 0 (onto the 31sts), one of 3 (common year) or 2 (leap year)
      onto 1 March, the rest of 1, then month by month in the last year. Integers, so exact.
- **The memo of `compound_growth`** (`_compound_growth`, an LRU cache of 4 096 entries) is keyed on the span, the rate
  as written (`0.05` and `0.050` are equal `Decimal`s with other digits), the convention, and the caller's `Decimal`
  precision and rounding.
- **The ACT/ACT year prefix.** `_act_act_years_before(start, end_year, …)` memoizes the pieces from the start to
  1 January of the end year, with the same precision-and-rounding key, in an LRU cache of 4 096 entries. A long run of
  dates from one start, such as a SIMPLE late-interest history, sums the years once per end year, with the same digits
  as the plain per-year sum.
- **`identifier_type`**: always `AUTO_GENERATED`, a UUID the engine generates.
- **`params_schema`**: a single `ui_component` field (`key: "_ui_component"`, `default: "scheduled_investment"`) tells
  the frontend to render the dedicated `ScheduledInvestmentEditor` instead of generic fields.
- **Events**: there is no `supports_events` flag. `get_history_value()` returns price points and events together, in
  `FAHistoricalData.events` (auto-generated and manual, filtered to the requested range).

---

## 🔗 Related Documentation

- 📖 [Scheduled Investment — User Guide](../../../user/assets/providers/scheduled-investment.md) — End-user configuration guide
- 📅 [Asset Events](events/index.md) — Event types, dedup strategy, MATURITY_SETTLEMENT
- 📐 [Day Count Conventions](../../../financial-theory/fundamentals/day-count.md) — ACT/365, ACT/360, 30/360, ACT/ACT
- 📊 [Asset Types](../../../financial-theory/instruments/asset-types/index.md) — CROWDFUND, BOND, etc.
- 💰 [Asset Architecture](architecture/index.md) — Sync pipeline and event persistence
- 📦 [Providers Overview](system_providers.md) — All available providers
