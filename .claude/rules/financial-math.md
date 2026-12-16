---
paths:
  - "backend/app/services/financial_math/**"
---

# Financial Math Layer (backend)

`backend/app/services/financial_math/` is the one home of LibreFolio's financial calculations (developer decision,
2026-10-11; `.github/copilot-instructions.md`, decision 10). This file holds the rules of the layer. The map of what
lives where, inside and outside the layer, is in `backend.instructions.md`, section «Financial Math — One Home».

**Frontend or backend — the pole star** (DEC-4 of release 1.5; developer, 16/12/2026). A calculation stays in the frontend only if the user sees it change in real time while typing or choosing: form fields, a selection, column filters, a slider. If it waits for the backend's data anyway, it belongs to the backend. Every frontend exception is declared where it lives, and in the list of rule 6 of the financial-math rule. Example: the Lots table footer sums the rows the user selects or filters, so it stays in the frontend (D-MF6(b) of release 1.3); the reward group row has fixed variants, so it comes from the backend.

## Modules

| Module | Calculation |
|---|---|
| `average_cost.py` | average purchase cost (WAC): pools, cost-basis steps, conversions, the conversions that could not be made, the unit cost of each movement (`movement_unit_costs`) |
| `native_cash.py` | cash per broker and currency: balances, value in the report currency on any day, period flows (with income in kind, REWARD, as a flow only: never a balance), FX results; the first day a broker's balance in a currency ends below zero (`first_negative_cash`, the cash half of the balance validator) |
| `income.py` | the income of a transaction in its own currency (`income_value`): a DIVIDEND's or INTEREST's cash amount, a REWARD's value on receipt (`cost_basis_override × quantity`, income in kind with no cash, project 79), unknown (None) when the value is missing; the income types (`INCOME_TYPES`, `IN_KIND_INCOME_TYPES`) every reader of income takes |
| `fx_rates.py` | the orientation of a stored FX rate, the pair kept once in alphabetical order and read from source to destination either way, in the rate's own number type (`oriented_rate`: FX conversion and storage, the planner); one over a rate at 15 significant digits half-even, the opposite direction a conversion result carries as `inverse_rate` for the frontend, which never divides a rate itself (`inverse_rate`, DF-8h-7); the rate a conversion's two amounts imply, `|to| / |from|` at 15 significant digits half-even, which the import's parse gives per pair as `pair_rates` and the AI Export's exposure reconciles against the resolved rate when a position's two measures share one sign (`implied_rate`, DF-8h-8; the form and the bulk editor compute the same quotient in the browser while the user types, rule 6); the unit rates a calculation reads by day, as steps answered on the asked days only (`AskedDayRates`); how many days back the stored row used for a day is (`fx_days_back`); the conversions asked and not made, per pair, for the data-quality report (`missing_pair_infos`) |
| `change_days.py` | the days something can change on: the days a reading of an FX pair can differ from the day before (`reading_change_days`), the days a reading really changes on a calendar (`change_days`), days with the day after each (`with_next_days`) |
| `ledger_totals.py` | control totals of the transaction ledger, with no price, rate or cost: cash per broker and currency, quantity per broker and asset (`compute_control_totals`, what a backup writes and a restore checks) |
| `returns.py` | simple ROI, TWRR and MWRR, as point values and daily series, and the simple ROI's capital, the net of the deposits (`net_invested_capital`, one rule for line and card); the Dashboard's MWRR rule, one for the card and every point of the line (`period_mwrr`, `period_mwrr_series`), and its TWRR rule (`period_twrr`, `period_twrr_series`: «—» at a value at or below zero) with the flows its simple ROI counts as capital (`period_roi_cash_flows`); cumulative and annualized returns, and whether a window is long enough to annualize (`annualizes`); a period's start (`rebase_to_period`); net holding return; gain or loss as a fraction of its base (`gain_loss_ratio`), of a group of holdings (`group_gain_loss`); a change as a fraction of the size of its base (`change_ratio`), and a holding's (or a group's) one-day change in percent of its value the day before, None within a cent of zero (`holding_day_change_percent`); the timing effect, MWRR − TWRR (`timing_effect`); the gain or loss a disposal realizes (`realized_gain`); the return between two prices (`price_return`), and of every value of a chart line from its first non-zero one (`returns_from_first_value`, the percentage view of the lots' price and WAC lines), as a float for the return series of risk and signals (`float_price_return`); the observed annualization factor of a return series, observations × 365 / days (`observed_annualization`); the change of a price or rate over the fixed periods of the Assets and FX tables, 1D … 5Y, in both orientations (`FIXED_PERIODS`, `fixed_period_dates`, `fixed_period_changes`); the gain that takes a value back to its peak after a drawdown (`required_recovery_return`) |
| `valuation.py` | value of a holding from quantity, price and `quote_base_quantity` |
| `trade_amount.py` | the unrounded unit price on the quote's axis (`unit_price_on_quote_axis`, `amount / quantity × base`), which `price_marks.py` reads for a trade's mark; the amount from a unit price (`amount_from_unit_price`) and the unit price from an amount (`unit_price_from_amount`), exact, rounded half-even at the 15th significant digit only when the result has more. The transaction form no longer calls a route: since W5-9 it computes its own in the browser |
| `fees.py` | a broker's fee on an order, `fixed + clamp(rate × notional, floor, cap)`, nothing for a zero notional (`calculate_fee`, generic on the number type: `Decimal`, `Fraction` or the planner's exact rational); the fees of both planner Tools, which the SCIP model linearizes and the exact replay computes (A0 of project 67) |
| `interest.py` | day count conventions — ACT/365, ACT/360, ACT/ACT, 30/360 (`calculate_day_count_fraction`) — simple interest (`calculate_simple_interest`), and daily compounding over a span in closed form (`compound_growth`): the primitives of the Scheduled Investment provider's accrual; a bond's annual coupon from its period coupon and frequency (`annual_coupon_rate`, `COUPONS_PER_YEAR`); ACT/ACT ICMA on a bond's coupon periods (`act_act_icma_fraction`) and a date whole months from a coupon date, end-of-month rule included (`anchored_coupon_date`) |
| `bond_duration.py` | a bond's first-order price change for a parallel move of its yield, −modified duration × Δy (`duration_price_change`), for a rise and a fall alike: the rising-rates scenario of an asset's «What if…?» (RN-25) |
| `coupon_calendar.py` | a bond's coupon calendar from the rule of its profile (`coupon_calendar`, PF-C1): the payment dates counted back from the maturity, the amount per 100 of nominal and how certain it is, the redemption and the loyalty bonus, the next payment seen from a reference day; the holder's figures — the amount for a nominal (`holder_amount`), how an income finds its payment (`match_incomes`, PF-D34), the state of a payment (`coupon_status`, PF-D33), the totals by month and of the summary; the holder's calendar of the portfolio report (`holder_calendar`, PF-C5): one payment day for a coupon and its bonus (PF-D55), its nominal at the start of the day and its state, `not_held` included, the redemption apart; the taxes linked to each income, at their broker's share, as a positive amount to subtract (`linked_taxes`); the rate stretches (`rate_periods`) and the days as lines of the totals (`payment_lines`) |
| `price_marks.py` | daily mark of an asset: market quote, same-day trade average (for an asset with no quote and no other movement yet, an incoming TRANSFER's cost, W-B94), last observation carried forward; the days with an observation (`observation_dates`) |
| `series_steps.py` | series as steps (D-P4, cure B): `value_at` (the point holding a day), `points_between` (the points of a window, clipped), `steps_from_rows` (the steps of the rows of the change days: identical runs merged with Decimals compared by `as_tuple`, `through`, gaps, clipping) — the one home of «the value of a day» for every step series |
| `yield_on_cost.py` | Yield on Cost of holdings, replayed from the transaction ledger |
| `weights.py` | a sum of parts that may be unknown, None as soon as one is (`sum_or_none`: a group over its brokers, a lot over its closures); a sum of parts a row leaves None when it has none of them, an absent part counting as zero, None only when none is there (`sum_absent_as_zero`: a group's realized result, income and fees); the sum of the parts that are known, None when none is (`sum_of_known`: a group of holdings as the NAV counts it, the treemap's groups); a part's share of a total, None on a total ≤ 0 (`share_of`, `percent_of`); the signed slices of an allocation, all None on a sum ≤ 0 (`slice_percents`, MF-C2); the slices summed by group, such as an asset type's family (`amounts_by_group`); gross weights (`gross_weights`); concentration — largest weight and Herfindahl index (`concentration`); the effective number of positions, 10 000 ÷ the index of the weights renormalized on their own sum (`effective_number_of_positions`, RN-15); the largest deviation of weights from their targets and the item that reaches it (`largest_weight_deviation_at`, the Rebalancer's, X14) |
| `splits.py` | the ADJUSTMENT rows linked to a SPLIT asset event (`load_split_links`, one query for every reader; `split_linked_ids`, the ids an average-cost replay rescales — WAC preview, auto cost), the rule for a usable ratio (`is_valid_split_ratio`), and the incoming adjustments without a cost linked to a SPLIT (`costless_incoming_split_adjustments`, what the event store asks before a SPLIT changes type — P-10), and the ratio a share change implies, exact to 15 significant digits (`exact_split_ratio`, the suggestion of an import's `possible_split` todo — W-B87, D4) |
| `holding_window.py` | how long a position has been held at its broker, from its quantity stream: the oldest lot still open (`oldest_open_lot_date`), a closed position's flight time (`closed_position_window`) and the move that closed it (`closing_move`, MF-CB: the Performance row's `closed_by`), how many times units left it in a period (`exits_in`); the quantity held at the start of a day (`quantity_at_start_of`, PF-D50: bought that day not yet, sold that day still) and the stretches held (`holding_spans`, PF-D56); a split rescales the open lots, never opens or consumes one |
| `fifo/` | FIFO lots: `models`, `eligibility`, `engine` (`run_fifo_lot_engine`; its events in `events`, its economic stage in `economics`; each lot's units and cost before and after each event, `lot_state_changes`) |
| `portfolio/` | daily portfolio state: `models`, `classifier`, `daily_state` (the replay, `DailyStateBuilder`: a position is held above `QUANTITY_DUST_THRESHOLD`, as the rows count it, MF-A6; its valuation half in `daily_state_valuation`, its internal transfers in `daily_state_transfers`), `marks` (the price of an asset on a day as the replay values it: `marked_price`, and `AssetMarks` on the engine's result, MF6-1), `allocation_parts` (an asset's classification by country and sector as steps, and the share of a day's value each voice gets, plan 68), `cash_pools` (the pools a deposit, withdrawal or cash transfer draws on), `derived_views`, `data_quality`, `period` (a period's boundary states, P&L and identity; the day's change of the total P&L, `day_change`), `contributions` (a position's figures in the Performance table: P22 transfer split, return on the start value, annualized window, closed positions, too short a flight to annualize, MF-A3), `asset_groups` (an asset held at several brokers as one row, the Dashboard's «Globale» view, project 74: the sum of its brokers' holdings, Performance rows, Yield on Cost and other effects, every ratio from the sums), `allocation_view` (the «Allocazione» tab's filtered allocation, lane 80: the slices of a selection by class — `type_rules.asset_type_content` — and its excluded assets and buckets, with what stays outside and what is excluded, base + outside + excluded = NAV; the class × dimension matrix; the selection's history in steps), `engine` |
| `lots/` | lots analysis math: `prices`, `conversions` (`FxRateResolver`, which reads its rates as steps, L1b; `convert_closure`: a closure's legs, each in its currency at its date), `economic_events`, `histories`, `summary` (a lot's figures: `residual_cost`, `lot_value`, `lot_summary_figures`, with its value per unit with all its P&L, the height of its bubble, `total_unit_value`; the unit cost of a lot's state before or after an event, `lot_state_unit_cost`), `average_cost_lines`, `scope_boundary` (a transfer leg whose partner sits outside the scope, read at its edge: `read_transfers_at_scope_boundary`), `ownership` (the replay at the owner's share of each broker, each piece at the share of the broker that holds it, as the positions count it, J-43: `shared_engine_result`, `shared_economic_events`, 78 Q), `change_days` (the days a daily series can change on and their expansion to every day of the window, L1a: `lot_change_days`, `analysis_event_dates`, `expand_to_days`), `reward_groups` (the REWARD lots of a broker as one row of the Lots table, in each variant of its «Open | Closed» toggle, with their column sums and the returns of the sums: `reward_lot_groups`) |

## Rules

1. **A calculation owns its whole problem.** It takes the plain data of the problem (movements, currencies, dates) and
   calls the infrastructure it needs: `fx.convert_bulk`, the base currency from `settings_service`, the thresholds of
   `data_quality_thresholds`, the cache. It reads its own data from the database only at named points: the portfolio
   engine (`portfolio/engine.py`, and the configured FX pairs of `portfolio/data_quality.py`), the Yield on Cost
   loaders, the ledger totals (`ledger_totals.compute_control_totals`, on the session it is given) and the split links
   (`splits.load_split_links` and `splits.split_linked_ids`, the rows of the transactions it is given).
2. **Callers call the layer, never the other way round.** The layer never imports orchestration services
   (`portfolio_service`, `broker_service`, `transaction_service`, `lots_analysis_service`), the API, AI Export, risk,
   PAC or signals.
3. **No silent fallback.** A missing rate, price or cost is reported — `MissingConversion`, `missing_fx`, a data-quality
   issue — and the value is unavailable: never a number, never the unconverted amount.
4. **No re-exports.** Every `__init__.py` of the layer holds only its docstring. Import a name from the module that
   defines it: tests patch module globals (`convert_bulk`, caches) on the module that reads them, and a re-export would
   make the patch mute.
5. **One implementation.** Before writing a calculation, search the layer; if it exists, call it, with parameters when
   your case differs. Never keep a local or partial copy elsewhere, and report any copy you find.
6. **The frontend computes none of these quantities.** Interactive measures (the measuring tool, what-if, and the
   aggregates of the lots the user chooses, D-MF6(b), and the trade amount of the transaction form, `txTradeAmount.ts`:
   one product or quotient on exact decimals, and the total of a parent with its linked charges, one sum per currency;
   and the Rebalancer's table «maximum acceptable cost», `planner/acceptableCost.ts`, on the preview's total and the
   levels' λ, with the «Custom» λ from the euros typed: developer decision of 21/11/2026, R1-F (b) of project 67, so a
   choice or a figure changes it at once; and the Targets step's summary row, `planner/limitSums.ts`, the limits typed
   summed on the preview's total, TL-4 of project 67; and the FX_CONVERSION pair's tooltip, `fx/fxConversionHelper.ts`,
   the implied rate from the two amounts typed and its spread from the market rate on the page, «—» without one, DEC-4
   of release 1.5, exact on the amounts' decimal text, never a float (DF-8h-8), in the transaction form and the bulk
   editor; the import's preview reads the rate its parse computed, `pair_rates`, and computes it the same way only
   once the user changed a leg's amount; and the split of an imported row into a trade and its charges, `import/splitRowCharges.ts`, beside
   `txTradeAmount.ts`; and the value proposed for «Create event» from a dividend or an interest, `events/eventValue.ts`,
   the income ÷ the quantity held at the start of the day × the quote base, both sent by the backend, developer decision
   of 15/12/2026, PF-E1, so the field fills as the window opens; and the reward lots group of the Lots table,
   `groupHeadRow` of `lots/unifiedLotsRows.ts`, column sums of the backend's lots, D-MF6(b)), and the charts' change from a base (`utils/core/changePct.ts`: the series on screen, re-read when the view, the zoom or the ruler changes), and the weights of a distribution while typed (`utils/core/distributionWeights.ts`: percentage ↔ share and the 100 % check, F-2) are the only exceptions, and each must be
   declared where it lives. The line, in one sentence (DEC-4 of release 1.5): a calculation stays in the frontend only
   if the user sees it change in real time as they type or choose; if it waits for the backend's data anyway, it
   belongs to the backend.
7. **Change Decimal precision or rounding only inside `decimal.localcontext()`**, never by mutating `getcontext()`.
   The portfolio replay runs in a worker thread under a copy of the request's context (J-45, `portfolio/engine.py`),
   and that copy shares the same `decimal.Context` object: a `getcontext().prec = …` in the replay would change the
   request's precision too, and the other way round.
8. **A schema may import a pure function of the layer**, never a service or anything that does I/O. A contract
   invariant reads the one formula instead of rewriting it: `schemas/risk/` checks a result's annualization factor
   with `returns.observations_per_year` (MF-D3). Pure means no session, no network, no file, no cache: a function of
   its arguments only.

## Adding a calculation

- Put it next to the calculations it relates to. A new problem gets a new module; a large engine becomes a
  sub-package with one module per step.
- Write its unit tests. Keep them pure where possible: replace `convert_bulk` on the module that reads it.
- Update the module map in `financial_math/__init__.py`, the table above, and the map in `backend.instructions.md`.

## Guards and tests

- `backend/test_scripts/test_services/test_financial_math/test_layer_boundaries.py` (`services financial-math`)
  parses every module of the layer: forbidden imports, docstring-only `__init__.py`, and the absence of the old homes
  (`services/portfolio_engine.py`, `services/fifo_lot_engine.py`, `services/price_resolver.py`,
  `services/yield_on_cost.py`, `utils/financial/`).
- Targeted selectors: `services financial-math`, `services roi-fifo-utils`, `services portfolio-engine`,
  `services lots-analysis-pure`, `utils roi-utils`. The test files keep their historical paths and names.
- Developer guide: `mkdocs_src/docs/developer/backend/financial_math/index.md`.
