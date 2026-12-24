# 📥 Planner Inputs and Outputs {: #contract }

The wire contracts of both Tools, the planner source that fills the draft, and the home of each calculation.

---

## 📨 Request {: #request }

Both requests (`schemas/pac_allocator/request.py`) are strict (extra fields refused), money and rates as decimal strings.
The common fields (`_PlannerScenarioInputBase`):

| Field | Meaning |
|---|---|
| `operation` | `"plan"` or `"preview"` |
| `snapshot`, `as_of`, `valuation_currency`, `provenance` | scenario identity, reference date, the currency in which amounts are compared, and the provenance records every fact points to |
| `assets[]` | identity, `quote` (`amount`, `currency`, `quote_base_quantity`, or `null`), optional `exposures`: one group per dimension and source (`dimension`, `provenance_id`, `category_ids[]`, `weights[]`) |
| `exposure_labels[]` | the name of each category the Assets use (`dimension`, `category_id`, `label`), once each |
| `brokers[]` | identity, `capabilities` (`whole_quantity` with `quantity_step`, or `monetary_amount` with `order_amount_step`), `fee_schedules` (`fixed_fee`, `rate`, `variable_floor`, `variable_cap`), `conversion_mode` (`manual` or `automatic`) |
| `existing_cash[]`, `contributions[]` | what can be spent: cash on a Broker (`available`, `selected`) and new money |
| `target_weights[]` | entries of kind `asset` (`asset_id`, `weight`), `cash` (`broker_id`, `currency`, `weight`) or `other_cash` (`weight`, once at most: [all the cash](#other-cash)), each with an optional `minimum` and `maximum`: an `amount` in the valuation currency or a `share` of `R` |
| `fx_rates`, `fx_spread_rate` | the one rate map and the one spread |

Per Tool:

| Field | `PacPlannerRequest` | `RebalancerPlannerRequest` |
|---|---|---|
| `policy` | `"proportional"` | `"invest_only"` or `"invest_and_sell"` |
| `target_fidelity` | `level` (`cost_aware`, `balanced`, `faithful`), `custom` (`lambda`), or `target_first` | the same |
| `funding_routes[]` | which source reaches which Broker and currency, with `priority` and an optional `transfer_cap` | absent: generated |
| `order_routes[]` | BUY only: per (Asset, Broker) `capability_id`, `priority`, `minimum_if_active`, `cap`, `execution_margin_rate`, optional `fee_schedule_id` | BUY or SELL (`side`), SELL only under `invest_and_sell`, on a position the request holds, with its own `fee_schedule_id` |
| `holdings[]` | absent | custody quantity, economic share, planning quantity, unit |
| `tax` | absent | `RebalancerTaxInput` (baskets, rates, regimes, carried losses, cost bases); the plan reads it only when a SELL route exists: then the rate, the regime and the cost of everything it may sell are required. The preview reads the cost bases with both strategies, for each position's unrealized gain |

- **Exposures are grouped** so that the request stays small: a category's name is written once, not on every Asset.
  `weights[i]` goes with `category_ids[i]`. A category without a name, a name no Asset uses and a second group for the
  same dimension and source are refused; a category listed twice in one dimension is the typed issue
  `allocation.duplicate_id`.
- **All the cash**{: #other-cash } (`other_cash`) is the cash with no target of its own, on every Broker and in every
  currency, and the contributions not deposited.
    - A `cash` entry at weight 0 is inside it, limits included. One with a weight is outside.
    - Its limits read the cash left at the end, never the money lost.
    - It opens no conversion and no transfer: it takes the money where it is.
- **`conversion_mode`** changes only how the plan is presented: numbered steps the user performs, or conversions the
  Broker performs when the orders execute. It changes no figure.
- **The wire is compact**: defaults live in the schema as `Field(default=…)`, and the normalizer and evaluator see the
  request with every default filled.
- **Codecs** are generated from the Pydantic models (see
  [Tool plugins](../../architecture/patterns/tool_plugins/index.md)).

---

## 📤 Result {: #result }

`PacToolOutput` and `RebalancerToolOutput` (`schemas/pac_allocator/preview.py`) are discriminated unions on
`result_state` of the plan's results and the preview's. The plan's states, with the Tool's own classes
(`PacPlanner…Result`, `RebalancerPlanner…Result` in `results.py`):

| `result_state` | `outcome` | Proof | Carries |
|---|---|---|---|
| `needs_input` / `invalid` / `unsupported` | n/a | none | `snapshot`, `issues` |
| `ready_incumbent` | `incumbent_found` | `optimal_proven` or `not_proven` | `primary_solution` (at least one step) |
| `ready_no_op` | `no_op` | `optimal_proven` or `not_proven` | `primary_solution` (every action list empty) |
| `ready_infeasible` | `infeasible_proven` | `infeasibility_proven` | no solution |
| `ready_no_incumbent` | `no_incumbent` | `not_proven` | no solution (a limit left none, or the only plan held was one the exact replay refuses) |

Every ready result also carries `snapshot` (with the scenario fingerprint), `catalogs`, `provenance`, `scenario_basis`
(with the fidelity as the request wrote it), `stop_reason`, `solver_evidence` and `issues`.

A solution (`PlannerPlanSolution` in `solutions.py`) has `asset_rows`, `cash_rows`, `other_cash_row`, `uninvested_row`,
`funding_actions`, `conversions`, `transfers`, `order_rows`, `ledger_rows`, `rounding_top_ups`, `exposure_rows`,
`accounting`, `costs`, `plan_accounts`, `score`, four tax lists and `objectives`, with `validation="decimal_verified"`.

`other_cash_row` is `null` when the request has no `other_cash` entry. Otherwise it has two forms:

- **with a weight**, `OtherCashItemRow`: before, target, after, residual and limits, as any item. It is the same money as
  `uninvested_row.untargeted_cash`, seen as an item, so a table that sums to 100 % shows one of the two;
- **with limits alone**, `OtherCashEntryRow`: the final value and the limits, outside every sum.

The tax lists are empty for a plan that sells nothing; otherwise:

| List | One row per | What it holds |
|---|---|---|
| `tax_basket_rows` | scope and basket with something in it, and scope with gains outside every basket (`basket_id: null`) | gains, losses, carried losses used, taxable, tax, loss left; amounts at the basket's reference rate. With no basket: the gains less the foreign withholding, taxed whole, and no loss (a loss outside every basket is only on its sale's row) |
| `tax_scope_rows` | scope with a sale | `nets_across_currencies`: a loss was used while the gains came in several currencies |
| `tax_reserves` | Broker and currency | the money the plan sets aside there |
| `asset_type_tax_rows` | type of Asset with a sale | gains, losses and domestic tax, split by the composition of each Asset; `null` for the part without a type |

A sale's row carries its own `foreign_withholding_tax` and `tax`. Its `explanation_keys` hold
`portfolio_rebalancer.tax_offset_across_currencies` where a Broker that withholds offset a loss against gains in several
currencies: which gain paid less is the plan's choice, and the Broker may make another.

What the engine keeps to itself is not in the result: the shortfall, the reserves, the losses, the rounding bound and the
remainder of the accounting identity stay in `ExactAccountingEvaluation` (`models/outcome.py`), which checks them.

`stop_reason` is `completed` when no stage stopped on a limit, otherwise `time_limit` or `node_limit`
(`planner_report.build_stop_reason`).

- **After a limit**, how far the cascade got depends on machine speed: the plan is valid and replayed, but it may
  differ on a faster machine.
- **With no plan**, only the published stages count (`planner_composition._told_by_its_stages`): a limit in the fixed order,
  which `score.tie_breaks` tells when there is a plan, leaves the search `completed`.
- **Fresh seeds**: the same request may publish another plan; the published run's seeds are in the solver evidence.

---

## 📥 Planner Source {: #planner-source }

`POST /api/v1/portfolio/allocation-source` (`portfolio_api.py::get_portfolio_allocation_source`) serves the planner's
explicit copy actions. It is **owner-only** (the Brokers selected must be owned by the caller), read-only and answered
with `Cache-Control: no-store`.

- **Request** (`PortfolioPlannerSourceRequest`, `schemas/portfolio/planner_source.py`): `as_of`, `target_currency`,
  `requested_sections`, `broker_ids`, `asset_ids` and `fx_pairs`.
- **Sections**: `assets`, `brokers`, `holdings`, `cash_balances`, `prices`, `classifications`, `wac_contexts`,
  `fx_quotes` and `current_distribution`.
- **Refusals**: a broker the caller does not own gives **403** before any private read
  (`portfolio_planner_source_broker_forbidden`); an unknown Asset gives **404**
  (`portfolio_planner_source_asset_not_found`).
- **No refresh**: it never calls a provider. Prices are the saved ones, FX the saved rates on or before the date.

The modules in `source/` build the sections (`entities.py`, `classifications.py`, `fx_quotes.py`, `wac.py`,
`distribution.py`, reads in `loaders.py`). The response carries no target, route or order, and every fact keeps a
`provenance_id`.

In the UI each copy shows **Copied**, **Manual** or **Modified** and does not follow its source. Pressing **Calculate
plan** re-reads the copied-and-unchanged facts first (`refreshCopiedFacts` in `planner/copies.ts`).

---

## 🧮 Where Each Calculation Lives {: #math-home }

The repository rule is one implementation per financial calculation, in
[`services/financial_math/`](../financial_math/index.md). The planner stays where it is but takes the common math from there
(`.claude/rules/backend.md`, «Financial Math — One Home»):

| Calculation | Home |
|---|---|
| Orientation of a stored FX pair (`rate` or its inverse) | `financial_math/fx_rates.oriented_rate`, called by `normalize/fx.py`, `evaluation/scenario.py`, `constraints/facts.py` and `source/wac.py` |
| Order fee `fixed + clamp(rate·notional, floor, cap)` | `financial_math/fees.calculate_fee`, called by `evaluation/economics.py` (the model's epigraph linearizes it; only the replay's value is published) |
| Largest deviation of weights from their targets | `financial_math/weights.largest_weight_deviation_at`, called by `rebalancer_report.py` |
| Position quantities and native cash of the selected Brokers | `financial_math/ledger_totals.position_quantities`, `financial_math/native_cash` (`source/loaders.py`) |
| Current distribution (valued by the portfolio engine) | `financial_math/portfolio/engine.PortfolioCalculationEngine` (`source/distribution.py`, lazy import) |
| Average cost shown in the copies | `services/portfolio/wac.compute_wac_iterative`, built on `financial_math/average_cost`, through `source/wac.py` |
| Exact rationals, quantum posting (`post_floor`, `post_ceiling`, `ceil_to_quantum_units`) | `pac_allocator/numeric.py` |
| FX: effective rate `rate·(1 − spread)`, the planning rate capped at the triangle through the valuation currency, the credit | `numeric.calculate_effective_fx_rate`, `calculate_planning_fx_rate`, `calculate_fx_credit` |
| Gain of a sale, foreign withholding, offset in a basket, tax, a sale's part of it | `financial_math/taxes.py`, called by `evaluation/taxes.py` and `evaluation/tax_lines.py` |
| Valuation, targets, `F`, `W`, `C`, `N`, accounting identity | `evaluation/economics.py` |
| `D` and `J` | `evaluation/facts.rebalancer_score_of` (read by the replay's objectives, the report's score, and the value «as the solver sees it», `evaluation/solver_view.py`) |
| Exposure aggregation of the report | `planner_report.build_exposure_rows`, `rebalancer_report.build_rebalancer_exposure_rows` |
| The table «Maximum acceptable cost» (`2·λ·d²/F` per level, the custom `λ` from euros) | `frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts`: a declared frontend exception (`@financial-math-exception`), on the preview's `total` and `fidelity_level_weights` |

The layer boundary test `test_services/test_financial_math/test_layer_boundaries.py` lists
`backend.app.services.pac_allocator` among the packages the layer must not import: the dependency runs from the planner
to `financial_math/`, never the other way.
