# 🛡️ Guards and Tests {: #guards-and-tests }

Two static tests keep each calculation in one place: the layer guard over the backend, the frontend exceptions gate
over the browser code. Each detector first proves, on synthetic sources, that it sees what it looks for.

---

## 🚧 The Layer Guard {: #layer-guard }

`backend/test_scripts/test_services/test_financial_math/test_layer_boundaries.py` parses with `ast` the source of every
module of the layer and, for the last two checks below, of every module of `backend/app`. It imports none of them: no
database, no server. It runs with the layer's tests:

```bash
./dev.py test services financial-math
```

Each scan must reach the modules it knows of, in the layer or in `backend/app`: a rule that asserts an absence never
passes on an empty scan.

### 🧱 Inside the Layer {: #guard-layer }

The guard fails when:

- **a module imports a caller** — an orchestration service, the API, AI Export, risk (`risk_plugins` included), PAC
  (`pac_allocator`, its planner source in `pac_allocator/source/` included) or signals (every `signal*` module),
  [rule 2](layer_rules.md#layer-rules). Every import counts, a lazy one inside a function or one under
  `if TYPE_CHECKING:` included. The infrastructure (`fx`, `settings_service`, `data_quality_thresholds`, `utils`, `db`,
  `schemas`) and the layer's own modules stay allowed;
- **an `__init__.py` holds anything besides its docstring** — an import, an assignment, `__all__` —
  [rule 4](layer_rules.md#layer-rules);
- **an old home exists again**, for example after merging an old branch. A `__pycache__` folder left behind by git does
  not count.

| Old home (must not exist) | Its calculations live in `financial_math/` |
|--------------------|--------------------------|
| `backend/app/utils/financial/` (with `roi_utils.py`, `valuation_utils.py` and a re-export `__init__.py`) | `returns.py`, `valuation.py`; nothing is re-exported |
| `backend/app/services/price_resolver.py` | `price_marks.py` |
| `backend/app/services/yield_on_cost.py` | `yield_on_cost.py` |
| `backend/app/services/fifo_lot_engine.py` | `fifo/`: `models.py`, `eligibility.py`, `engine.py` |
| `backend/app/services/portfolio_engine.py` | `portfolio/`: `models.py`, `classifier.py`, `daily_state.py`, `derived_views.py`, `data_quality.py`, `engine.py` |

The sync builders of `LotsAnalysisService` that never touch the database are functions of `lots/`; the service keeps
the orchestration, the database loaders, the response builders and the analysis' data-quality report (see
[Lots Analysis Service](../transactions/lots_analysis_service/index.md#code-layout)).

### 📆 The Interest Primitives {: #guard-interest }

The day count conventions and simple interest of the Scheduled Investment provider live in `interest.py`:
`calculate_day_count_fraction()` with its three helpers (`_calculate_act_fixed()` for ACT/365 and ACT/360,
`_calculate_act_act()`, `_calculate_30_360()`), and `calculate_simple_interest()`. The provider imports them from there
and keeps `_compute_maturation_dates()`, which reads the domain's maturation frequency, and its accrual walk (see
[Scheduled Investment Provider](../assets/provider_scheduled_investment.md#accrual-walk)).

The provider's file stays, so the guard follows the names rather than a file. It fails when one of the five is not
defined exactly once in `interest.py`, or is defined anywhere else in `backend/app` — a method, a nested function or a
fallback under `except ImportError` included.

`compound_growth()`, also in `interest.py`, is not among the five. It gives daily compounding over a span,
`Π (1 + r × Δt(d − 1, d))`, in closed form, at a cost that does not grow with the span:

- one power under ACT/365 and ACT/360;
- under ACT/ACT, the first and last years' days, and one power each for the whole common and the whole leap years
  between;
- under 30/360, one power per step size (0, 1, 2 or 3 days over 360), from exact integer step counts.

It is memoized (`_compound_growth`, an LRU cache of 4 096 entries) on the rate as written and the caller's `Decimal`
precision and rounding; `_calculate_act_act()` memoizes its full-year prefix the same way (`_act_act_years_before`),
with the digits of the per-year sum. Its one caller is COMPOUND late interest (see
[Scheduled Investment Provider](../assets/provider_scheduled_investment.md#late-interest)).

### ✂️ The Rows Linked to a Split {: #guard-split }

The last check over `backend/app` keeps one question in one place, «which rows are linked to a SPLIT asset event»,
[rule 5](layer_rules.md#layer-rules). It fails when a module names `AssetEventType.SPLIT` anywhere but its two allowed
homes:

- `services/financial_math/splits.py`, the one loader of those rows;
- `services/transactions/event_suggestions.py`, a UI mapping of event type to transaction type that loads nothing.

**What counts.** Every shape that reaches the member: `AssetEventType.SPLIT`, `models.AssetEventType.SPLIT`, an alias
bound by `from … import AssetEventType as X`, `AssetEventType("SPLIT")`, `AssetEventType["SPLIT"]`,
`getattr(AssetEventType, "SPLIT")`. Nothing else does: a comment, a docstring, another enum's `SPLIT` member, the string
`"SPLIT"` on its own.

**What to do instead.** Read the linked rows through `splits.py`: `split_linked_ids()`, or `load_split_links()` when
the ratio, the event or the dates matter. Before a SPLIT changes type, the event store asks
`costless_incoming_split_adjustments()`.

An allowed home that does not name the member is a stale entry, and fails too.

---

## 🚦 The Frontend Exceptions Gate {: #frontend-exceptions-gate }

`frontend/src/financialMathExceptions.gate.test.ts` guards [rule 6](layer_rules.md#frontend-exceptions) over the `.ts`
and `.svelte` sources of `frontend/src` — tests, mocks and generated API clients aside — and fails when:

- a file of its list, `DECLARED_EXCEPTIONS`, lacks `@financial-math-exception` in its leading JSDoc block, followed by a
  description of at least 20 characters;
- any other source contains the tag, even in a comment or a string;
- a power whose exponent holds 365 (`Math.pow(…, …365…)`, `**`, `**=`) appears outside the listed files that
  annualize, flagged `annualizes: true`: the measuring tool and the compound curve. Powers are found with the
  TypeScript and Svelte parsers, so comments and strings never count.

The gate runs with the chart-safety unit tests:

```bash
./dev.py test front-portfolio chart-safety-unit
```

---

## 🎯 Targeted Test Selectors {: #test-selectors }

| Command | Runs (under `backend/test_scripts/`) | Covers |
|---------|--------------------------------------|--------|
| `./dev.py test services financial-math` | `test_services/test_financial_math/` | the pure layer tests and the layer guard (list below) |
| `./dev.py test services roi-fifo-utils` | `test_services/test_financial/` | Returns, FIFO lots, price marks, Yield on Cost, the portfolio engine (`test_portfolio_engine/`), and the portfolio and lots services that call them |
| `./dev.py test services dust-threshold` | `test_services/test_financial/test_portfolio_engine/test_daily_state_dust_threshold.py` | `DailyStateBuilder` holds a position only above the dust threshold ([held positions](portfolio_outputs.md#held-positions)); also run by `roi-fifo-utils`, so it is out of `all` |
| `./dev.py test services ownership-share-option` | `test_services/test_financial/test_ownership_share_option.py` | `apply_ownership_share=False` on the report and the positions series ([the whole broker](portfolio_engine.md#whole-broker)); also run by `roi-fifo-utils`, so it is out of `all` |
| `./dev.py test services portfolio-engine` | `test_services/test_portfolio_engine_vnext.py` | `DailyStateBuilder` |
| `./dev.py test services lots-analysis-pure` | `test_services/test_lots_analysis_pure.py` | `lots/` and the service's sync builders; a pure unit |
| `./dev.py test utils roi-utils` | `test_utilities/test_roi_utils.py` | `returns.py` |
| `./dev.py test utils day-count` | `test_utilities/test_day_count_conventions.py` | `interest.py`: the four day count conventions (`calculate_day_count_fraction()`) and simple interest (`calculate_simple_interest()`) |

**What `services financial-math` covers**, a pure unit: no shared database, no server (`test_ledger_totals.py` and
the loader tests of `test_splits.py` open private SQLite files under `tmp_path`):

| Module | Tests |
|---|---|
| `average_cost.py` | `test_average_cost.py`; `movement_unit_costs()` in `test_period_and_unit_costs.py` |
| `native_cash.py` | `test_native_cash.py`; the first negative cash day, `test_first_negative_cash.py` |
| `weights.py` | `test_weights.py`, with the largest deviation from targets; the allocation views on a sum at or below zero, `test_allocation_non_positive_sum.py` |
| `ledger_totals.py` | `test_ledger_totals.py` |
| `significant_digits.py` | `test_significant_digits.py`, with its single definition in `backend/app` |
| `splits.py` | `test_splits.py` |
| `returns.py` | the period rebase and the return ratios, `test_returns_rebase_and_ratios.py`; the verified MWRR root, `test_mwrr_verified_root.py`; the MWRR rule (`period_mwrr()`, `period_mwrr_series()`), `test_period_mwrr.py`; the TWRR rule and the simple ROI's capital (`period_twrr()`, `period_twrr_series()`, `period_roi_cash_flows()`), `test_period_twrr_and_roi_flows.py`; `required_recovery_return()`, `test_required_recovery_return.py`; `float_price_return()` and `observed_annualization()`, `test_series_returns.py`; `fixed_period_dates()` and `fixed_period_changes()`, `test_fixed_period_changes.py` |
| `portfolio/period.py` | `test_period_and_unit_costs.py` |
| `portfolio/marks.py` | `marked_price()` and `AssetMarks`, `test_asset_marks.py` |
| `portfolio/contributions.py` | what a row is made of, what enters its base and the return on it, `test_portfolio_contributions.py`; the days its annualized return covers, `test_contributions_short_flight_and_open_base.py`; the row and the chart on one base, end to end, `test_positions_contribution_one_base.py` |
| `portfolio/asset_groups.py` | an asset summed over its brokers, `test_asset_groups.py` |
| `interest.py` | `compound_growth()` against the day-by-day product in a 60-digit context, `test_compound_growth.py`; the ACT/ACT fraction across years, digit for digit with the year loop, and its memo, `test_act_act_fraction.py` |
| `valuation.py`, `fx_rates.py`, `series_steps.py`, `trade_amount.py` | `price_per_unit()`, `at_unit_rate()`, `daily_mean()`, `quantity_for_amount()`, and `share_of()` on the planner's exact numbers with its declared exception at a zero reference (`zero_reference_share()`), `test_d0bis_k3b_homes.py` |
| the layer | the layer guard, `test_layer_boundaries.py` |

The folder holds one file per subject, more than this table lists: list it before you add a test, and add yours
beside the subject it covers.

!!! note "Test files keep their historical names"

    `test_roi_utils.py`, `test_fifo_lot_engine.py`, `test_price_resolver.py` and the `test_portfolio_engine/` folder
    keep the names of the modules they were written for, and import from the layer.
