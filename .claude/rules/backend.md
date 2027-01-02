---
paths:
  - "backend/**"
---

# Backend Reference

## Structure

```text
backend/
├── app/
│   ├── api/v1/                # REST API endpoints (~82)
│   ├── db/models/             # SQLModel ORM models, one module per domain
│   ├── schemas/               # Pydantic schemas (I/O validation)
│   ├── services/              # Business logic
│   │   ├── platform/                 # app startup/shutdown steps, middleware stack, static site, DB bootstrap; scheduler, container registry, date sentinels, data-quality thresholds, per-series exports, instance backup, instance key, config checks, readiness, provider pauses
│   │   ├── files/                    # uploaded static files and their previews
│   │   ├── email/                    # optional SMTP email: config checks, transport, budget, templates
│   │   ├── asset_source_providers/   # yfinance, JustETF, CSS Scraper, Scheduled Investment
│   │   ├── fx_providers/             # ECB, FED, BOE, SNB, MANUAL
│   │   └── brim_providers/           # 11 broker import plugins
│   ├── config/                # env vars, paths, get_data_dir(): the only place that reads os.environ
│   └── utils/                 # Shared utilities
├── alembic/                   # Database migrations (001_initial.py)
├── test_scripts/              # Full test suite (850+ tests, 8 categories)
└── data/
    ├── prod/                  # sqlite/app.db, broker_reports/, logs/
    └── test/                  # Same structure, isolated
```

## Detailed Instructions (auto-loaded by path)

| Scope | Instruction file |
|-------|-----------------|
| DB & Alembic | `.claude/rules/backend-db.md` — models, enums, migrations, session |
| Pydantic Schemas | `.claude/rules/backend-schemas.md` — common.py, naming, design rules |
| Asset Providers | `.claude/rules/backend-providers-asset.md` — base class, cache, thread isolation |
| FX Providers | `.claude/rules/backend-providers-fx.md` — central banks, MANUAL sentinel |
| BRIM Plugins | `.claude/rules/backend-providers-brim.md` — broker import, fake asset ID flow |
| Every plugin family | `.claude/rules/backend-plugins.md` — the rules the seven plugin families share |
| Technical Signals | `.claude/rules/backend-signals.md` — plugins, runtime, status and data policy |
| Risk Engine | `.claude/rules/backend-risk.md` — analytics, DB-free context, workers, i18n keys |
| Tool Platform | `.claude/rules/backend-tools.md` — Pydantic contracts, isolated jobs, registry |
| Testing | `.claude/rules/backend-testing.md` — pytest patterns, fixtures, coverage |
| Lint & Format | skill `lint-format-backend` — ruff + black, rules, workflow |
| Dead code | skill `lint-format-backend` — `./dev.py lint --dead-code` (vulture), test-only detection |

## Auth

- Cookie-based sessions (JWT in HttpOnly cookie)
- Multi-worker: JWT stateless (no session store)
- The first account of an instance without accounts is an administrator (registration, in any mode); with
  `LIBREFOLIO_ADMIN_EMAIL` (F02) that administrator is created at startup instead, and activates through a
  single-use `/setup` link (`services/accounts/bootstrap_admin_service.py`)
- Broker roles: Owner / Editor / Viewer

## Financial Math — One Home

Every financial calculation — purchase cost, P&L, capital, NAV, returns, FX valuation, yields — has exactly one
implementation. Its home is `backend/app/services/financial_math/` (developer decision, 2026-10-11). The rules of the
layer — its boundaries, imports and guards — are in `.claude/rules/financial-math.md`, auto-loaded for that folder.

1. **Search before writing.** Before computing anything financial, look in `financial_math/` and in the table below. If
   the calculation exists, call it — with parameters when your case differs — instead of deriving it again.
2. **Add there.** A new calculation goes into `financial_math/`, next to the ones it relates to, with its unit tests.
3. **No local or partial copies.** A loop over transactions that recomputes cost, capital, NAV or P&L outside these
   engines is a defect, even when it serves a single card or export: read the engine's output instead.
4. **Report copies.** Report any copy you meet, old or new, to the coordinator (backlog 38 or the consolidation lot).
   Before closing work that touched financial math, search the project for copies of what you changed.

| Calculation | Where it lives |
|---|---|
| Average purchase cost (WAC), cost-basis steps and conversions | `services/financial_math/average_cost.py` |
| Cash per broker and currency, its daily value, FX results on cash, the first day a balance ends below zero | `services/financial_math/native_cash.py` |
| The income of a transaction: cash income (DIVIDEND, INTEREST) and income in kind (REWARD, its value on receipt, no cash) | `services/financial_math/income.py` (`income_value`; the in-kind flows of `native_cash.py` read it) |
| The days something can change on: an FX reading's candidate days, the days a reading changes, the day after each | `services/financial_math/change_days.py` |
| Control totals of the ledger (backup manifest, restore check). Whoever changes the method (`CONTROL_TOTALS_VERSION`) keeps the earlier calculation too: a backup is compared with the method it was written with, so a restore never answers «other version» for a backup this app can restore. Tell the hosting coordinator before the release (developer decision, 23/12/2026) | `services/financial_math/ledger_totals.py` |
| Daily portfolio state: NAV, capital baseline, P&L, per-broker contributions; the price of an asset on a day as the replay values it (`AssetMarks`, on the engine's result) | `services/financial_math/portfolio/` (`daily_state.py` and its two mixins, run by `engine.py`; `AssetMarks` and `marked_price` in `marks.py`) |
| A period's boundary states, P&L and identity; the day's change of the total P&L | `services/financial_math/portfolio/period.py` |
| A position's period contribution (Performance table): the transfer split between brokers, the one base of its percentages (start value + what entered in the period), annualized window | `services/financial_math/portfolio/contributions.py` |
| An asset held at several brokers as one row (Dashboard «Globale», project 74): its holding, Performance row, Yield on Cost and other effects summed over its brokers, every ratio from the sums | `services/financial_math/portfolio/asset_groups.py` |
| The filtered allocation of the «Allocazione» tab (lane 80): the slices of a selection of classes, without the excluded assets and buckets, what stays outside and what is excluded (base + outside + excluded = NAV), the class × dimension matrix, the selection's history in steps; an asset's class is `services/assets/type_rules.py`'s `asset_type_content` | `services/financial_math/portfolio/allocation_view.py` |
| The weights of a perimeter (every broker, some of them, or a slice of assets) on a list of dates: each asset's share of the value, None when it was not held that day or was held without a value (told apart), and the exact share of cash with the value in transit (`weights_on_dates`, TJ-B2 of release 1.5) | `services/financial_math/portfolio/weights_on_dates.py` |
| What a day's purchases gained from the price paid to the close, minus the costs linked to them or to nothing and the slip of the day's conversions (`DayPurchases`, on the daily state and on each `NAVSnapshot`): the TWRR of a day with new money reads it (TJ-P0b of release 1.5) | `services/financial_math/portfolio/purchase_gain.py` |
| Owned or sold short: when a position is open and its direction, the owned part of each asset that every group counts, the shorts apart with their total, the base of the shares with shorts (SH-3 of release 1.5) | `services/financial_math/portfolio/short_positions.py` |
| The days each asset of a perimeter was held, the ones sold since and the days in transit included (`asset_held_spans`): the observation days of the portfolio's risk series (TJ-P0b of release 1.5); the positions held at the end of a day, with quantity, value, cost and unrealized gain (`positions_held_on`): the start of the Performance table, so the engine's run knows no start of the period (EX-P2) | `services/financial_math/portfolio/held_spans.py` |
| The daily returns, unrounded, of a perimeter — the whole portfolio, a broker, or a slice of assets — from one engine run, in steps, with the days whose value is not known (`perimeter_returns`): the historical risk reads it. The money each position's movements put in or took out, which makes a slice's value a return (`PositionMoney`, on the engine's result as `position_days`) (TJ-P1 of release 1.5) | `services/financial_math/portfolio/perimeter_returns.py`, `position_money.py` |
| FIFO lots and realized gains | `services/financial_math/fifo/` |
| Lots analysis: lot summary and histories, what each lot's cost is (`cost_basis.py`: known, a free reward, not known), economic events, average cost lines, transfers at the scope's edge, the replay at the owner's share of each broker (`ownership.py`, 78 Q), the reward lots of a broker as one row of the Lots table with its sums and returns (`reward_groups.py`; the return of a group by what each lot's cost is, `summary.selection_return`, EX-L1) | `services/financial_math/lots/` |
| Simple ROI, TWRR, MWRR (and the Dashboard's MWRR and TWRR rules for card and line, the simple ROI's capital, the days whose value is not known: `is_observation`), annualization, a period's start (rebasing), net holding return, G/L ratio (of a holding or a group), a change as a fraction of its base (a holding's one-day change percent too), the timing effect, realized gain, unrealized gain (`unrealized_gain`, value less cost before fees and taxes: the Rebalancer's positions, PN-PL), price return (also as a float for a return series, and a chart line's from its first value), a value rebased to 100 (`index_base_100`), the observed annualization factor of a return series (`DAYS_PER_YEAR`, its validator, and both conversions between calendar days and observations), the fixed-period changes of a price or rate (1D … 5Y, both orientations), the gain that recovers a drawdown | `services/financial_math/returns.py` |
| Holding value from quantity and price; the price of one unit of a quote on a base (`price_per_unit`, in the caller's number type: the planner's too) | `services/financial_math/valuation.py` |
| A trade's unit price on the quote's axis (`unit_price_on_quote_axis`, read by `price_marks.py` for a trade's mark) and the quantity an amount buys at a unit price (`quantity_for_amount`); amount ↔ unit price, exact up to 15 significant digits (the transaction form computes its own in the browser since W5-9) | `services/financial_math/trade_amount.py` |
| The orientation of a stored FX rate (a pair read from source to destination, either way); one over a rate at 15 significant digits, the opposite direction the frontend shows (`inverse_rate`); the rate a conversion's two amounts imply, at 15 significant digits, which the import's parse gives per pair and the AI Export's FX exposure reads (`implied_rate`, `pair_rates`, DF-8h-8); the unit rates a calculation reads by day, kept as steps and answered on the asked days only (`AskedDayRates`, P3); a value under the day's unit rate (`at_unit_rate`: a quote's prices; an amount and a holding's value, open, high and low in the replay) | `services/financial_math/fx_rates.py` |
| Day count conventions (ACT/365, ACT/360, ACT/ACT, 30/360, and ACT/ACT ICMA on a bond's coupon periods), simple interest, daily compounding over a span in closed form, a bond's annual coupon from its period coupon (`annual_coupon_rate`) | `services/financial_math/interest.py` |
| A bond's first-order price change from its modified duration, −D_mod × Δy (`duration_price_change`, the rates scenario of an asset, RN-25) | `services/financial_math/bond_duration.py` |
| A bond's coupon calendar from its profile (dates, amount per 100, certainty, redemption, loyalty bonus, next payment from a reference day) and its holder's figures (amount for a nominal, income ↔ payment match, state, totals by month and of the summary), PF-C1; the holder's calendar of the portfolio report (payment days, nominal at the start of the day, state, loyalty bonus on the nominal held since the issue, redemption apart), PF-C5, PF-C8; the taxes linked to each income, at their broker's share and in their own currency (`linked_taxes`), and its net (`net_of_taxes`) | `services/financial_math/coupon_calendar.py` |
| Daily price mark of an asset for valuation | `services/financial_math/price_marks.py` |
| A series as steps (date … through): the value of a day, a window, the steps of the change rows, the mean over days (`daily_mean`, the AI Export's average NAV) | `services/financial_math/series_steps.py` |
| Yield on Cost | `services/financial_math/yield_on_cost.py` |
| The 15 significant digits a stored decimal keeps (`REAL_SIGNIFICANT_DIGITS`), the half-even rounding of a computed or an imported value to them (`round_to_significant`) and the count of a value's digits (`digit_counts`), which the columns and input limits of `db/` read too; standard library only | `services/financial_math/significant_digits.py` |
| Stock splits linked to the ledger: their rows, the usable ratio, the incoming adjustments without a cost a SPLIT may not lose by a retype, and the ratio a share change implies (`exact_split_ratio`, an import's «possible split») | `services/financial_math/splits.py` |
| The Rebalancer's table «maximum acceptable cost»: rows around a round reference (`base unit × 10^x` nearest to 5 % of the total, TL-9), `2·λ·d²/F`, the custom `λ` from euros | the page, `frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts`: a declared frontend exception (developer decision, 2026-11-21, R1-F (b) of project 67), on the preview's `F` and the levels' `λ` of `services/pac_allocator/models/targets.py` (`FIDELITY_LEVEL_WEIGHTS`). Not to be moved back: the plan reads `λ`, never the table |
| Weights and concentration: a sum of parts that may be unknown (`sum_or_none`), a sum of parts that may be absent, an absent part counting as zero (`sum_absent_as_zero`: a group of holdings as the NAV counts it too), a share of a total (`share_of`, in the caller's number type; the planner's one declared exception, a zero value weighing 0 on a zero reference as SLIP-0 §5.2.2 asks, is `pac_allocator/evaluation/limits.py` `zero_reference_share`, DEC-5), allocation slices and their sums by group (an asset type's family, `amounts_by_group`), the base of a ratio over parts of either sign (`sum_of_sizes`), gross weights, largest weight and Herfindahl index, the effective number of positions (N_eff = 10 000 ÷ HHI over the weights renormalized on their own sum, RN-15), the largest deviation of weights from their targets (the Rebalancer's, X14) | `services/financial_math/weights.py` |
| Holding window of a position: oldest lot still open, a closed position's flight time, the quantity at the start of a day, the one held without a break between two days and the stretches held (PF-D50, PF-C8, PF-D56) | `services/financial_math/holding_window.py` |
| FX conversion | `services/fx/conversion.py` (`convert_bulk`) |
| Technical indicators | `services/signal_plugins/` (the plugins), `services/signals/` (runtime, contract, registry) |
| Risk metrics: the statistics of a return series (volatility, VaR, drawdown, correlation) | `services/risk/metrics.py` |
| The same statistics over rolling windows, all windows in one pass: counted in observations (the rolling signals), or in calendar days up to a list of instants, each window with its own length and annualization factor, one series or two on the days they share (the trajectory, TJ-B1 and TJ-B4) | `services/risk/rolling.py`, held to `risk/metrics.py` by `test_risk_metrics_oracle.py` and `test_risk_rolling_windows.py` |
| The portfolio's level on every day of any stretch of its life, from its daily returns: never at zero, the lost and the unknown days apart (`level_chain`; the trajectory and the yearly returns read it) | `services/risk/level_chain.py` |
| The day that closes a period of the portfolio's returns: the last one its value moved on after the last observation, none when it did not move (`closing_move`; the measures of a period, the trajectory's windows and the yearly returns read it) (TJ-B8 of release 1.5) | `services/risk/level_chain.py` |
| The days a benchmark stands at its last price beside a portfolio's real history, for the comparison of a period and for the trajectory's windows (TJ-B9 of release 1.5) | `services/risk/benchmark_days.py` |
| The returns by calendar year of a series, with its breaks (`calendar_year_returns`), and what they are read on: the portfolio's whole life and each benchmark inside it (TJ-B7 of release 1.5) | `services/risk/metrics.py`, `services/risk/yearly.py` |
| Each window's opening on that level in the trajectory: a lost or unknown day costs only the windows that hold it (TJ-B4) | `services/risk/portfolio_track.py`, held to `portfolio_twrr_returns` by `test_risk_trajectory_portfolio.py` |
| Risk simulation and optimization | `services/risk/quant/` |
| A broker's fee on an order: `fixed + clamp(rate × notional, floor, cap)`, nothing for a zero notional (the fees of both planner Tools, A0 of project 67) | `services/financial_math/fees.py` (`calculate_fee`) |
| The tax on sales: a sale's gain `proceeds − fee − sold cost`, the foreign withholding, the offset of gains and losses in a basket (carried losses first), the domestic tax and each sale's part of it | `services/financial_math/taxes.py`; who meets whom and which cell pays is the planner's (`services/pac_allocator/evaluation/tax_lines.py`, applied by `evaluation/taxes.py`) |
| The implied rate of an FX_CONVERSION pair (one quotient of the two amounts typed) and its spread from the market rate, in the transaction's tooltip | the page, `frontend/src/lib/features/fx/fxConversionHelper.ts`: a declared frontend exception (DEC-4 of release 1.5), on the amounts the user types and the market rate already on the page, exact on their decimal text (DF-8h-8), for the transaction form and the bulk editor; null, «—», without a usable market rate. The import's preview reads the rate its parse computed (`fx_rates.implied_rate`, `pair_rates`), and computes it the same way only once the user changed a leg's amount |
| The weights of a distribution while typed (countries, sectors): a percentage as its share, their total, the check that they make 100 % (F-2) | the page, `frontend/src/lib/utils/core/distributionWeights.ts`: a declared frontend exception, as they change while the user types |
| The charts' flows by bucket: the income, costs and deposits of the days a chart groups into a week, a month or a year, summed | the chart, `frontend/src/lib/components/charts/timeSeriesAggregation.ts` (`aggregateSumSeries`): a declared frontend exception (DEC-4 of release 1.5, FS-E8), at the resolution the user's zoom and the chart's width choose; the days and their amounts are the backend's |
| The moving risk/return chart between two published instants: a point's position, size, error bars and line slope mixed for the animation | the chart, `frontend/src/lib/components/charts/scatterTrajectory.ts`: a declared frontend exception (release 1.5, Trajectory, E8), while the user moves the time bar; every written figure is that of a published instant |
| The planner of the PAC allocator and the Portfolio rebalancer: the SCIP model and the exact replay, which call the formulas above | `services/pac_allocator/` |

Risk, signals and the planner stay where they are, but take the common math — returns, annualization, conversions, average
cost, valuation — from `financial_math/`. The frontend computes none of these (`CLAUDE.md`,
decision 1), but for its declared exceptions (`.claude/rules/financial-math.md`, rule 6). The line, in one sentence
(DEC-4 of release 1.5): a calculation stays in the frontend only if the user sees it change in real time as they type
or choose; if it waits for the backend's data anyway, it belongs to the backend.

A calculation moves into `financial_math/` when it is a general financial formula or when something outside its
subsystem needs it; until then a statistic of a return series stays in `risk/metrics.py`. This split can change as the
code grows: when it does, move the code and update this table in the same change.

`utils/` holds leaf functions only: they never import services; anything that needs FX, assets or other services
belongs to a service layer, such as `financial_math/` (developer decision D-P7, 2026-10-12). Its folders group them by
type: `utils/asset/` (sectors, geographic areas, identifiers, display-name locale), `utils/fx/` (currencies),
`utils/runtime/` (version, client network address, TTL caches, sliding-window rate limits in `rate_window.py`, pauses
after a remote's «too many requests» in `cooldown.py`, the minimum interval between two calls of a plugin to its site in `pacing.py`, the causes of an exception and the «reported» mark in
`errors.py`); `datetime_utils`, `json_utils` and `decimal_utils` stay
at the root. The truncation to the database precision reads the models, so it lives in `db/precision.py`.

## Errors: never lose the cause

The developer's rule (19/10/2026): when something fails, the useful information is printed, in the server log and in
the browser console (lot H-60).

- **A broad `except` that turns a failure into a fallback, a result field or an HTTP error logs it once, where it is
  caught**: `logger.warning(...)` or `logger.error(...)` with `exc_info=exc` and the identifiers of what failed (ids,
  codes, component), never personal data, addresses or secrets. A caught exception that only becomes `str(exc)` in a
  response is lost to the log, and the text of an internal error never goes to the client.
- **Keep the chain**: `raise NewError(...) from exc`. A wrapper that stores its cause sets `__cause__`, or carries it
  in a `cause` attribute (`utils/runtime/errors.py` reads both).
- **The client gets a code, never a message or a stack.** Every response carries `X-Request-Id`, and every log line of
  the request carries `request_id` (`services/platform/request_id.py`). A 5xx body adds `request_id` and `error_type`,
  the class name of the root cause, to its `detail` (`api/server_errors.py`, `services/platform/failure_report.py`); a
  closed `reason_code` says more when the client can act on it. The message, the type and the traceback go to the log.
- **The safety net, not a second line.** A warning or a higher line written with an exception, or inside the `except`
  that handles it, marks it as reported for the request the line carries (`logging_config.LibreFolioBoundLogger`): the
  5xx handler then writes nothing more for that request. Otherwise it writes the failure once: an error line with the
  traceback of a cause nobody logged, a warning line for a 5xx raised without a cause. One exception object can reach
  several requests (a single-flight build hands its failure to every request waiting on it): a request whose failure
  another request logged already gets a short warning, «Request failed with an error already logged», with its own
  `request_id` and `logged_with_request_id`, never the traceback again (H-60r). An exception that leaves the app is
  answered by `security_headers.py` and logged there, once per request; uvicorn's own line for it is dropped.
- **A failure handed to several consumers is written with its traceback once**: a memoized failure, a single-flight
  build. Before writing `exc_info=error`, ask `traceback_reported(error)` (`utils/runtime/errors.py`); when a line
  carried it already, write the consumer's line without `exc_info`, naming `logged_with_request_id`
  (`traceback_reporting_request(error)`), as the AI Export `BuildContext._build` does.
- **`logger.exception()` writes one JSON line at `ERROR`, its traceback inside it.** The log stays JSON (developer
  decision D1): the message is the `event` key.
- **Catch what you expect.** A broad `except Exception` is an isolation boundary and says so in a comment. A parsing
  probe whose failure *is* the answer («is this a date?») may return without logging, and says so too.

## Where to Find Things

| What | Where |
|------|-------|
| DB Models | `backend/app/db/models/` (one module per domain; import every name from the package) |
| API Schemas | `backend/app/schemas/*.py` |
| Business Logic | `backend/app/services/*.py` |
| App startup and shutdown: one line per step (`STARTUP_STEPS`, `SHUTDOWN_STEPS`), run by `lifecycle.py`; middleware, outermost first (`MIDDLEWARE_STACK`); MkDocs and SPA serving; DB create/migrate at startup. `main.py` only wires them | `backend/app/services/platform/app_lifespan.py`, `lifecycle.py`, `middleware.py`, `static_site.py`, `database_bootstrap.py` |
| Errors (H-60): the request id of every request, the body and the log line of a 5xx, the causes of an exception and its «reported» mark | `backend/app/services/platform/request_id.py`, `failure_report.py`, `backend/app/api/server_errors.py`, `backend/app/utils/runtime/errors.py` |
| Platform services (scheduler, data-quality thresholds, per-series exports `series_export.py`, instance backup `instance_backup/`, instance key `derive_key()`, startup config checks, readiness `/system/ready`, provider pauses after HTTP 429 `provider_cooldown.py`, shutdown budget `shutdown_budget.py`, sleep and wake `sleep_wake/`: the user's activity and the work in progress) | `backend/app/services/platform/` |
| Uploads and file previews | `backend/app/services/files/` |
| Email (optional SMTP: transport, hourly budget, templates in 4 languages, config checks) | `backend/app/services/email/` (config in `backend/app/config/email.py`; sliding-window limiter in `backend/app/utils/runtime/rate_window.py`) |
| API Endpoints | `backend/app/api/v1/*.py` |
| Config & Data Paths | `backend/app/config/` (base in `__init__.py`, one module per owner section; env vars are read only here; secrets through `env_secret()`, which also reads `NAME_FILE`; every variable documented in `.env.example`, new lines commented; a new security `Settings` field states its `managed` value in `PROFILE_DEFAULTS` in the same lot, or why `managed` keeps the code default (H-39)) |
| FX Providers | `backend/app/services/fx_providers/` |
| Asset Providers | `backend/app/services/asset_source_providers/` |
| Broker Import | `backend/app/services/brim_providers/` |
| System & Health | `backend/app/api/v1/system/` (one module per resource) |
| Test Suite | `backend/test_scripts/` |
