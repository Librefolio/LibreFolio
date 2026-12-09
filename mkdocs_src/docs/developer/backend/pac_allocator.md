# 🧮 Planner Engine (PAC allocator and Portfolio rebalancer)

One engine serves two Tools. The **PAC allocator** plans one contribution cycle: given the cash the user chooses to
spend, the Assets they may buy, the Brokers that sell them and the target weights, it answers *which orders bring the
result as close as possible to the target*. The **Portfolio rebalancer** does the same for a portfolio that is already
invested: it starts from the user's holdings and cash and plans the purchases, deposits, conversions and transfers that
bring the whole portfolio towards its targets. Neither places an order or reads the database: each is an atomic
[Tool](../architecture/patterns/tool_plugins/index.md) that computes a plan from the scenario it is handed, and the plan is
a proposal to evaluate.

This page is for developers who change the engine, its contracts or the surfaces around it. It describes what the code
does today. What the user sees is in the user guides of the
[PAC allocator](../../user/tools/pac-allocator/index.md) and of the
[Portfolio rebalancer](../../user/tools/portfolio-rebalancer/index.md).

!!! info "Scope today: purchases only, in both Tools"

    The PAC is the engine's «Invest only» problem with no holdings (docstring of `plan_pac_allocation` in `planner.py`).
    The Rebalancer's request accepts only the strategy `invest_only` and refuses any SELL order route at the schema
    (`RebalancerPlannerRequest` in `schemas/pac_allocator/request.py`); the interface shows «Invest and sell» as a
    disabled card marked «coming soon» (`planner/steps/RebalancerStrategyStep.svelte`). Sales and taxes are **modelled
    but unreachable**: the exact domain keeps `sell_quantum` decisions, the SELL ledger families, the tax formulas (`numeric.calculate_taxable_gain`,
    `calculate_tax_reserve`) and the
    `RebalancerTaxInput` section, but the normalizer always builds `sell_context=None`, the primary policy view
    disables every `sell_quantum` decision, and the SCIP model fails closed (`LedgerPostingScopeError`) on any scenario
    that would post a SELL family. No operation reaches them.

---

## 🗺️ Package Map {: #package-map }

| Path | Role |
|---|---|
| `backend/app/schemas/pac_allocator/` | The wire contracts of both Tools: `request.py` (input), `preview.py` (the preview's answers and the Tools' output unions), `results.py`, `solutions.py`, `rows.py`, `evidence.py`, `issues.py`, `exact.py`, `base.py` (shared types and the issue codes) |
| `backend/app/services/tool_plugins/pac_allocator/plugin.py` | `PacAllocatorTool`: registers the two services `pac_allocator` and `portfolio_rebalancer`, owns the time envelope and dispatches `compute` on `tool_code` and `operation` |
| `backend/app/services/pac_allocator/planner.py` | `plan_pac_allocation` and `plan_rebalancing`: one body (`_plan`, `plan_exact_scenario`), the product chosen by a `_Product` |
| `backend/app/services/pac_allocator/preview.py` | `preview_pac_allocation` and `preview_rebalancing`: the numbers shown before the calculation, without the optimizer |
| `backend/app/services/pac_allocator/normalize.py`, `issues.py`, `limits.py` | Wire request → exact scenario; the closed issue taxonomy; the three limit checks before the calculation |
| `backend/app/services/pac_allocator/models.py` | Exact domain records (scenario, policy view, candidate, evaluation), `FIDELITY_LEVEL_WEIGHTS` |
| `backend/app/services/pac_allocator/evaluation/` | The exact evaluator: policy view, bounds, reachability, economics, constraint facts, objective values, limits |
| `backend/app/services/pac_allocator/compiler.py`, `constraints/`, `objectives.py`, `posting_reserve.py` | Policy view → SCIP model: variables, hard constraints (a package, one module per family), objective stages, the rounding reserves |
| `backend/app/services/pac_allocator/solver.py` | The lexicographic SCIP search of one run |
| `backend/app/services/pac_allocator/seed_runs.py` | Three runs of one request, each with its own seed, in processes |
| `backend/app/services/pac_allocator/proof.py` | The only place that turns SCIP statuses into a proof, and that merges the seeded runs |
| `backend/app/services/pac_allocator/ledger.py`, `numeric.py` | Broker × currency postings; `ExactRatio` and the plan's exact money formulas |
| `backend/app/services/pac_allocator/planner_report.py`, `rebalancer_report.py`, `plan_sequence.py`, `wire_numbers.py` | Exact evaluation → wire result; the order of the plan's steps; exact number → wire number |
| `backend/app/services/pac_allocator/progress.py` | The plan's phases, `PLANNER_PHASES` |
| `backend/app/services/pac_allocator/source/` | The read-only **planner source** behind the copy actions (the only part that touches the database) |
| `backend/app/api/v1/portfolio_api.py` | `POST /api/v1/portfolio/allocation-source` |
| `backend/app/api/v1/tools.py` | `POST /api/v1/tools/compute`, `POST /api/v1/tools/compute/stream`, `GET /api/v1/tools/catalog` (generic, not planner-specific) |
| `frontend/src/lib/features/tools/pac-allocator/planner/` | The planner UI of both Tools: draft, copies, request builder, preview, result views |
| `frontend/src/lib/features/tools/portfolio-rebalancer/RebalancerPlannerTool.svelte` | The Rebalancer's renderer: sets the Rebalancer profile and mounts the common planner shell |

---

## ⚖️ Two Tools, One Engine {: #two-tools }

Both services run the same normalizer, policy view, compiler, objective, solver, seeded runs, replay, proof and report
(`planner.py`, `_plan` and `plan_exact_scenario`). What differs is the request, and a few rules the normalizer and the
model apply by product (`scenario.product`, `"pac"` or `"rebalancer"`):

| | PAC allocator (`pac_allocator`) | Portfolio rebalancer (`portfolio_rebalancer`) |
|---|---|---|
| Request | `PacPlannerRequest`, `policy: "proportional"` | `RebalancerPlannerRequest`, `policy: "invest_only"` |
| Holdings | none (the scenario refuses them) | `holdings[]`, valued at the quote: `V⁰` of every Asset |
| How money moves | the `funding_routes[]` the request declares (source, Broker, currency, `priority`, `transfer_cap`) | generated by the normalizer: a **deposit** from every contribution to every Broker with a buy route (`_rebalancer_deposits`), and a **transfer lane** between every ordered pair of the active Brokers that have a route, selected cash or a cash entry, in every currency of their cash, the contributions, the quotes of their routes or their cash entries (`_rebalancer_lanes`) |
| Cash entries in `target_weights` | limits only; a weight other than zero is `pac_allocator.cash_weight_unsupported` | a weight and limits; a weighted cash entry is a term of the distance |
| The reference `R` | `fixed_reference`: the cash its routes can bring to a purchase | `F`: the whole wealth that enters the plan, holdings plus selected cash and contributions |
| The cash rule in SCIP | none: one decision per funding route | `constraints/pool.py`: one signed balance per cash cell, the lanes held at zero and derived from the balances |
| Solution | `PacPlanSolution`: `transfers` and the four tax lists always empty, `cash_rows` hold only the entries with a limit, exposures on the invested value | `RebalancerPlanSolution`: transfers, cash items on `F`, exposures of the whole portfolio with its cash |
| «No operation» | no order, no deposit, no conversion | the same, and no transfer either |

Both requests carry a `target_fidelity` (a level, a custom `λ`, or «Target first»), the same limits on entries
(`minimum`, `maximum`: an amount, or a share of `R`), the same FX map, Brokers, capabilities and fee schedules.

---

## 🔀 Data Flow {: #data-flow }

```mermaid
flowchart TD
    UI["Planner UI<br/>draft in the browser"]
    SRC["POST /portfolio/allocation-source<br/>owner-only, read-only"]
    DB[("Database")]
    CMP["POST /tools/compute<br/>or /tools/compute/stream"]
    TOOL["PacAllocatorTool.compute<br/>(worker process)"]
    PREV["preview_*<br/>normalize + do-nothing replay"]
    PLAN["plan_pac_allocation<br/>plan_rebalancing"]
    OUT["Tool result"]

    UI -- "copy actions" --> SRC
    SRC --> DB
    SRC -- "copied facts" --> UI
    UI -- "request" --> CMP --> TOOL
    TOOL -- "preview" --> PREV --> OUT
    TOOL -- "plan" --> PLAN --> OUT
```

Two boundaries shape the design:

- **The engine is pure computation over its request.** A plan depends on the request alone, never on what the tables
  hold when it runs. The guard `backend/test_scripts/test_services/test_pac_planner_engine_boundaries.py` parses every
  engine module (everything under `pac_allocator/` except `source/`, and the Tool plugin) and fails if one imports
  `pac_allocator.source`, `sqlalchemy`, `sqlmodel` or `backend.app.db`.
- **The database is read only by the source.** Filling the draft from the user's own data is a separate, explicit step
  before the calculation (see [Planner Source](#planner-source)).

!!! note "The browser computes no result"

    The request builder (`planner/request.ts`) checks shape and same-unit problems only; every economic rule
    (reachability, fees, FX closure, minimums, feasibility) stays in the backend, and a missing price or rate is answered
    by the backend with `needs_input`. The one declared exception is the table «Maximum acceptable cost»
    (see [Where each calculation lives](#math-home)).

---

## 🧰 The Tool Envelope {: #tool-envelope }

`PacAllocatorTool` (`tool_plugins/pac_allocator/plugin.py`) declares two `ToolService`s on one plugin, so both share its
`contract_version` and `implementation_version`, `2.0.0`:

| | `pac_allocator` | `portfolio_rebalancer` |
|---|---|---|
| Input | `PacPlannerRequest` | `RebalancerPlannerRequest` |
| Output | `PacToolOutput` | `RebalancerToolOutput` |
| UI | `component_key="pac-allocator"`, version `2.0.0` | `component_key="portfolio-rebalancer"`, version `1.0.0` |
| Documentation | `user/tools/pac-allocator/` | `user/tools/portfolio-rebalancer/` |

Each service answers two operations, both declared `pure` with no deduplication, 262 144 bytes of parameters and
512 KiB of result (the platform clamps the byte limits to its own, see
[Tool plugins](../architecture/patterns/tool_plugins/index.md)). `plan` is declared **not** `deterministic`: every request
draws fresh seeds (see [Seeded runs](#seeded-runs)), and among plans that reach the same score, when the tie-breaks do
not settle on one, the seed picks it; `preview` runs no search and stays `deterministic` (the developer's decision of
04/12/2026, no seed in the user's hands):

- **`plan`**: the optimization. Its limits come from `plan_policy(turns)`, below.
- **`preview`**: the numbers the screen shows before the calculation (see [The preview](#preview)). It claims no engine
  window and declares no phases: the platform's default limits hold (`_PREVIEW_POLICY`).

`compute` dispatches on `tool_code` and on the request's `operation`, never on the shape of the parameters.

### ⏱️ The plan's time limits {: #time-limits }

Only one number is a product decision: **30 s per search run** (`RUN_LIMIT_MS = 30_000`). A plan runs three searches
(`RUN_COUNT = 3`, `seed_runs.py`), never more at once than the usable CPUs, so the machine may need `T` turns
(`turns_for(usable_cpus)`, the ceiling of 3 ÷ CPUs). Every other value is derived from `T`, by `plan_policy`:

```text
engine   = T × 30 000 + (T − 1) × 5 000     the runs' window; 5 000 = RUN_GRACE_SECONDS between turns
soft     = engine + 14 000
job      = soft + output_reserve              platform default, 1 000
request  = ingress + queue + job + cleanup + response_reserve
client   = request + 6 000
```

| Usable CPUs | `T` | `engine_timeout_ms` | `soft_timeout_ms` | `job_timeout_ms` | `request_timeout_ms` | `client_timeout_ms` |
|---|---|---|---|---|---|---|
| 3 or more | 1 | 30 000 | 44 000 | 45 000 | 59 000 | 65 000 |
| 2 | 2 | 65 000 | 79 000 | 80 000 | 94 000 | 100 000 |
| 1 | 3 | 100 000 | 114 000 | 115 000 | 129 000 | 135 000 |

`queue_timeout_ms` and `cleanup_timeout_ms` are 5 000 in every row. The plugin declares the one-turn row as `operations`
and the whole table as `operations_by_usable_cpus`; the platform picks the row once, with `operations_for`
(`services/tools/catalog.py`), the last row whose CPU count the machine reaches. The margin of `request_timeout_ms` is
zero: raising `queue`, `cleanup` or `job` by one millisecond makes the operation policy invalid, and an invalid policy
removes the **whole Tool** from the catalog. The module header of `plugin.py` states the 30 s as provisional and not
measured at representative scale.

`compute` claims the engine window with `context.claim_engine_window(post_engine_reserve_ms=2_000)` and calls the
planner with `solver_time_budget_seconds = min(30 s, window)`, one run's limit, and `solver_window_seconds = window`, the
whole window of the turns. The 2 s reserve is a deliberate over-reserve for the exact replay and the report.

### 🚨 Failures and the log {: #failures }

An unexpected exception is logged by `_log_engine_failure` (exception class and code location only, never the message
or amounts) and re-raised, so the platform answers `execution_failed`. The one exception is `reason`, the message of a
class in `MESSAGE_SAFE_ERRORS`, a closed list matched by exact type: `ExactReplayRejectedError`, `SolverStageError` and
`SeededRunsFailedError`; `test_pac_planner_tool_api.py` scans every place that raises them. `SeededRunsFailedError` (no
run of the three could be published) is answered `execution_failed` with `retryable=True`.

On the three-run path an exception **inside a run** never reaches `compute`: `seed_runs` catches it in the run's process,
logs its class and code site (`Planner run failed`), and counts the run as one with no result (see
[Seeded runs](#seeded-runs)). What reaches `compute` there is an exception raised before the runs (normalizer, policy
view) or `SeededRunsFailedError`. The defects of the search (`ExactReplayRejectedError`, `SolverStageError`,
`SolverInfeasibilityContradictedError`) propagate to `compute` only on the single-run path (fewer than two seeds).

### 📶 Progress phases {: #progress }

`plan` declares `progress_phases=PLANNER_PHASES` (`progress.py`): `validate`, `model`, `search`, `verify`, `report`, in
that order. The planner calls `context.report_progress` before each phase (`report_phase`); `search` carries `step` and
`total` over the named stages of the cascade (the canonical tie-break stages are not counted, `solver._solve_stages`).
With several runs, `seed_runs` forwards the furthest named stage any run has started, as a step of the whole
(turn × stages + stage). A message carries a phase name and at most two counts, never a datum of the scenario. The
platform forwards the phases on `POST /api/v1/tools/compute/stream`, a stream of JSON lines ending with the result
line; the frontend reads it in `frontend/src/lib/features/tools/computeStream.ts`.

The generic transport (executor, worker process, codecs, `tools.py` routes) is described in
[Tool plugins](../architecture/patterns/tool_plugins/index.md).

---

## 👁️ The Preview {: #preview }

`preview_pac_allocation` and `preview_rebalancing` (`pac_allocator/preview.py`) read the same request as `plan`, with
`operation: "preview"`, through the engine's own normalizer, then replay the **do-nothing plan** in exact arithmetic
(`evaluate_do_nothing`). No compiler, no solver, no SCIP import. A ready answer (`result_state: "preview_ready"`)
carries:

| Field | PAC | Rebalancer |
|---|---|---|
| `total` | the cash the plan invests, `fixed_reference` | `F`, the plan's reference |
| `items` | — | every target entry today, value and weight on `F` (Assets, every cash entry of the request, and an «other cash» item for what no entry holds); they cover `F` whole |
| `fidelity_level_weights` | the `λ` of the three levels, from `FIDELITY_LEVEL_WEIGHTS` | the same |
| `limit_problems` | the limit checks that make the plan `invalid` | the same |

Two leniencies separate it from `plan`: limits that contradict each other or the portfolio do not stop it (they move
from `issues` to `limit_problems`), and targets that do not sum to one yet are counted on equal neutral weights
(`COUNTED_ANYWAY`, `_counted_with_neutral_weights` in `normalize.py`). A request that cannot be counted at all answers
`preview_needs_input`, `preview_invalid` or `preview_unsupported` with the normalizer's issues. The frontend builds the
table «Maximum acceptable cost» from `total` and `fidelity_level_weights`
(`planner/acceptableCost.ts`); the plan never reads that table, only `λ`.

---

## ⚙️ The Pipeline {: #pipeline }

`plan_pac_allocation(request, *, checkpoint, solver_time_budget_seconds, solver_window_seconds, progress, seeds)`, and
`plan_rebalancing` with the same arguments, in `backend/app/services/pac_allocator/planner.py`:

```mermaid
flowchart TD
    N["normalize"] -- "not ready" --> F["needs_input / invalid /<br/>unsupported result"]
    N -- "exact scenario" --> V["build_exact_policy_view"]
    V --> S["three seeded runs<br/>seed_runs.run_seeds"]
    S --> M["proof.merge_seeded_runs"]
    M --> R["published run's result"]
```

One **run** is the whole path below, with its own seed (`_single_run`):

```mermaid
flowchart TD
    P["prudent model<br/>compile + SCIP cascade"]
    W["wide model<br/>compile + SCIP cascade"]
    RP["exact replay<br/>+ rounding top-ups"]
    RW["exact replay, top-ups<br/>+ cash-limit notes"]
    NI["no plan:<br/>infeasible or no incumbent"]
    OK["proof + report"]

    P -- "plan" --> RP --> OK
    P -- "reported infeasible" --> W
    P -- "no plan in time" --> NI
    W -- "plan" --> RW --> OK
    W -- "infeasible, none,<br/>or replay refuses" --> NI
```

It never raises on a planning outcome (infeasible, budget exhausted): those are results. Two defects of the search fail
**a run**: `ExactReplayRejectedError` and `SolverInfeasibilityContradictedError` (see [Replay and rounding](#replay)).
On the three-run path such a run counts as a run with no result and the merge publishes another; the request fails only
with `SeededRunsFailedError`, when no run can be published. On the single-run path (fewer than two seeds) they propagate
to the caller.

!!! warning "No package-level export"

    Neither plan function is re-exported from `pac_allocator/__init__.py` (`__all__` is empty). The import chain
    `planner → compiler → pyscipopt` would load SCIP into every consumer of the package. Import them by module path. A
    subprocess test pins that importing the package leaves `pyscipopt` out of `sys.modules`
    (`test_pac_planner_planner.py::test_scip_import_isolation_in_subprocess`).

### 1️⃣ Normalize {: #normalize }

`normalize_pac_plan` and `normalize_rebalancer_plan` run `_PlannerV2Normalizer.run`, which validates in this order:
snapshot and provenance, assets, brokers, holdings (Rebalancer only), cash, contributions and funding routes, order
routes, FX rates, targets, current portfolio (Rebalancer only), FX pair closure, FX coherence. In the Rebalancer the
funding routes it validates are the generated deposits (`_rebalancer_deposits`). Every finding is a `PlannerIssue` with
a code from a closed taxonomy (79 codes, `PlannerIssueCode` in `schemas/pac_allocator/base.py`; a module-level check in
`issues.py` fails the import if the count changes). Issues are de-duplicated and sorted canonically
(`canonicalize_issues`), and the **availability** is the strongest error kind present:

| Error kind present | Availability | Result |
|---|---|---|
| `missing` | `needs_input` | `…NeedsInputResult` |
| `invalid` (no `missing`) | `invalid` | `…InvalidResult` |
| `unsupported` (neither) | `unsupported` | `…UnsupportedResult` |
| none | `ready` | the scenario is built and the search runs |

On `ready`, `build_scenario` produces the immutable `ExactPlannerScenario`: every decimal string becomes an `ExactRatio`
(a rational on Python integers), fee schedules are instantiated per route currency, the currency minor unit is
**derived from CLDR through babel** (`currency_minor_unit`), never read from the request, and the target fidelity
becomes `λ` (`exact_fidelity`: a level reads `FIDELITY_LEVEL_WEIGHTS`, a custom `λ` is taken as written, «Target first»
has none). Then the three **limit checks** run on the built scenario (`check_limits`, `pac_allocator/limits.py`): a
minimum above its maximum, minimums summing beyond the reference, a maximum below today's value
(`allocation.bound_min_above_max`, `bounds_min_sum_exceeds_reference`, `bound_max_below_current`); any of them makes
the plan `invalid`.

Checks worth knowing before touching the contracts:

- **Targets**: every Asset needs a weight, each in `[0, 1]`; the weights of every entry (Assets, and in the Rebalancer
  the cash entries) sum to exactly one (`allocation.target_weight_missing`, `target_weight_out_of_range`,
  `target_total_not_one`).
- **Money to invest**: with no selected cash and no contribution at all, `allocation.no_selected_funding` (`missing`,
  hence `needs_input`).
- **Quote**: a missing quote is `allocation.price_missing` plus `quote_base_quantity_missing` (both `missing`, hence
  `needs_input`); a non-positive price or quote basis is `invalid` (`allocation.nonpositive_price`,
  `invalid_quote_basis`).
- **FX map**: `fx_rates` is one map keyed by an alphabetically sorted pair `"AAA/BBB"`, the value being units of `BBB`
  per unit of `AAA`; a rate must be positive, the spread must lie in `[0, 1)`. `fx_spread_rate` is one spread for the
  whole scenario, applied once to every actual conversion.
- **FX closure**: a pair is required between every referenced currency and the valuation currency, and between every
  cash-pool currency of a Broker and the quote currency of each Asset it can buy (`allocation.fx_rate_missing`).
  Conversions are always direct: no chains.
- **FX coherence** (`validate_fx_coherence`): a buy conversion whose path through the valuation currency would beat the
  direct rate is refused (`allocation.fx_rate_inconsistent`). Rates carry ten decimals, so the check tolerates the
  first-order storage error of the three rates; inside that band the evaluator plans the conversion at the triangle
  (`numeric.calculate_planning_fx_rate`).
- **Current portfolio** (Rebalancer): holdings worth nothing in total are
  `portfolio_rebalancer.nonpositive_current_portfolio` (`missing`).
- **Implicit zeros**: an absent fixed fee or fee floor is zero; a BUY route without a `fee_schedule_id` pays no
  commission (the normalizer instantiates an implicit zero schedule whose id contains `~`, a character forbidden in
  caller ids, so ids cannot collide); an absent `transfer_cap` transfers the whole selected amount.

### 2️⃣ Policy view {: #policy-view }

`evaluation/evaluator.build_exact_policy_view(scenario, purpose="primary")` fixes the **decisions** the solver may take.
All are non-negative integers ("quanta") with finite bounds from `evaluation/bounds.py`:

| Decision id | Family | One quantum is | Upper bound |
|---|---|---|---|
| `funding:<funding_route_id>` | `funding_transfer` | the currency's minor unit | `min(transfer_cap, selected)` floored to the unit; `0` when the source Broker equals the destination Broker |
| `fx:<key>` | `fx_debit` | the source currency's minor unit | the resource bound, converted to that currency |
| `buy:<route_id>` | `buy_quantum` | the capability's `order_step` (units, or an amount) | resource bound over the execution price (whole quantity) or the resource bound (amount), capped by the route `cap` |
| `transfer:<key>` | `broker_transfer` | the currency's minor unit | the resource bound, converted to that currency (Rebalancer lanes only) |
| `sell:<route_id>` | `sell_quantum` | the capability's `order_step` | **disabled** in the primary view (`evaluation/policy.py`) |

The *resource bound* is the value already invested plus the selected funding plus a small margin, all in the valuation
currency (`_total_resource_bound`). FX decisions are **one per Broker and ordered currency pair**
(`reachability.fx_decision_specs`): a pair exists where a buy route of the Broker is quoted in the destination currency,
or a cash entry of the Broker has a weight or a minimum in it, and the source is one of that Broker's pool currencies
(`buy_pool_currencies`).

The view also lists the **objectives** in cascade order (`references._objective_codes`) and one canonical
**tie-break** vector (`canonical_tie_breaks`), so that, among equal plans, the choice is unique when that tie-break
closes; when it does not, the seed picks among them (see [Seeded runs](#seeded-runs)).

### 3️⃣ Compile {: #compile }

`compile_policy_program(scenario, view, *, outer=False)` builds one SCIP model with an integer variable per decision
(bounds from the view; the Rebalancer's `broker_transfer` variables are held at zero), the hard constraints of the
`constraints/` package and the objective stages of `objectives.py`. Its scope guard
(`_require_supported_scope`) accepts the PAC `proportional` policy and the Rebalancer, `primary` purpose only. The
constants are not re-derived: the compiler gets the per-Asset `target_value`, `fixed_reference`, `F` (initial wealth),
the reference `R` (`evaluation/limits.plan_reference`) and the cash targets from **one probe call** of the public
`evaluate_exact_candidate` with the do-nothing candidate, then resolves the limits against `R`
(`resolve_scenario_limits`).

The rows the model writes (`constraints.compile_hard_constraints`):

| Rows | Module | Meaning in the model |
|---|---|---|
| `FUNDING_WITHIN_SELECTED` | `funding.py` | the transfers out of one source do not exceed what was selected |
| `FUNDING_NO_OPPOSITE_LANES` | `funding.py` | of two opposite funding routes between two Brokers in one currency, one at most (an SOS1 constraint on their amounts) |
| `NO_SHORT_OR_LEVERAGE` (with `FX_SOURCE_CASH`) | `cells.py` | each Broker × currency cell stays non-negative |
| `FX_CREDIT_POSITIVE` | `cells.py` | an active conversion posts a non-zero credit |
| `ORDER_MIN_IF_ACTIVE` | `orders.py` | the route's measure is zero or at least its active floor (a `buy_active` binary) |
| fee epigraph | `fees.py` | linearizes the fee `fixed + clamp(rate·notional, floor, cap)`; a `fee_capped` binary exists where the cap can bind |
| `FX_NO_RELAY` | `fx.py` | on a Broker, a currency either receives conversions or gives them, never both |
| `ENTRY_VALUE_WITHIN_LIMITS` | `limits.py` | the final value of an Asset or of a cash cell between its resolved limits |
| the cash rule (Rebalancer) | `pool.py` | see below |

Caps, quantization and disabled decisions are variable bounds. Every Big-M is derived from a route's own bounds, never
an arbitrary constant.

**Money is continuous, each rounded posting less its reserve.** The replay rounds every posting against the plan (see
[Rounding](#rounding)); the model takes each `buy_debit`, `buy_fee` and `fx_credit` at its exact amount less one minor
unit where it can round (`posting_reserve.posting_reserves`, `RESERVE_ENABLED = True` in both Tools), so a plan the model
holds never ends a cell short after rounding. Only those three rounded families are modelled
(`_MODELLED_ROUNDED_FAMILIES` in `constraints/cells.py`); a scenario that would post another one (the SELL and tax
families) fails closed with `LedgerPostingScopeError`.

**The prudent model and the wide one.** By default the model is prudent: every plan it holds the replay accepts (the
reserves above, the limit rows written on integers or tightened inward). With `outer=True` it is the wide model, which
holds every plan the replay could accept (the reserves on the side that admits, no margin on the limit rows): only its
«infeasible» is a proof. The planner solves the wide model only when the prudent one reports infeasible
(`_single_run`).

**The Rebalancer's cash rule** (`constraints/pool.py`). Instead of one decision per lane, each cash cell of a currency
the lanes carry has one signed integer `pool_net` (positive receives, negative sends); per currency the balances sum to
zero, so money cannot go back and forth. A cell sends at most its own money: its cash and its deposits (`pool_native`),
and a cell that receives a conversion sends nothing (`own_first`). The lanes' decisions are set from the balances when
the candidate is read (`derive_transfer_quanta`), and the exact replay checks the same rule as `TRANSFER_NO_RELAY`. The
PAC has no cash rule (`create_pool_variables` returns `None`).

!!! note "The SCIP fee variable never reaches the result"

    The model may leave the fee variable above its minimum where no stage presses it down. Every fee the result shows
    comes from the exact replay (`financial_math.fees.calculate_fee`, called by `evaluation/economics.py`), not from SCIP.

### 4️⃣ The objective {: #objective }

Both Tools minimize the same objective (`references._objective_codes`, `objectives.build_objective_cascade`). The first
stage depends on the fidelity; the tie-breaks follow, and choose only among plans no worse on what precedes them:

```mermaid
flowchart LR
    A["plan_score<br/>(a level or a custom λ)"] --> C["operation_count"]
    B["target_distance → wealth_loss<br/>(«Target first»)"] --> C
    C --> D["route_priority"] --> E["canonical tie-breaks"]
```

The terms, in exact arithmetic (`evaluation/facts.rebalancer_score_of`, `evaluation/economics.py`):

| Term | Value (valuation currency) |
|---|---|
| `R` | the reference: `fixed_reference` in the PAC, `F` in the Rebalancer (`evaluation/limits.plan_reference`) |
| `F` | initial wealth: the value already invested plus the selected cash and contributions |
| `W` | final wealth: the final value of the Assets, plus every cash cell, plus the contributions no route deposited |
| `C` (`wealth_loss`) | `F − W`: fees, spreads, execution margins and rounding the plan spends |
| residual of an Asset | its final value `−` `w · R` |
| residual of a cash entry | its final cash `−` `w · R`, for every cash entry with a weight (Rebalancer only: the PAC's are zero) |
| `N` (`uninvested`) | `R −` the final value of the Assets `−` the final cash of the weighted cash entries |
| `D` (`target_distance`) | the sum of the squared residuals, plus `N²` |
| `J` (`plan_score`) | `λ · D / R + C` |

So a weighted fidelity is **one score**, `plan_score = λ·D/R + C`: the money a plan spends competes with the distance it
removes, at the rate `λ`. «Target first» minimizes `target_distance` first, then `wealth_loss`. `λ` per level is
`FIDELITY_LEVEL_WEIGHTS` in `models.py`:

| Level | `λ` |
|---|---|
| `cost_aware` | 1/4 |
| `balanced` | 1 |
| `faithful` | 4 |

In SCIP (`objectives._rebalancer_parts`), each residual goes into a variable of its own, `r = residual / √R`, and one
epigraph variable per residual squares it (`squared ≥ r²`), so the distance SCIP sums is already `D/R`. The
`plan_score` stage is `λ·(D/R) + C` at scale 1; the `target_distance` stage minimizes `D/R`, at scale `1/R`. The first stage
declares a band, one SCIP feasibility tolerance (`1e-6`) per quadratic row (times `λ` in `plan_score`), because SCIP may
accept each square that much below the truth; the seeded runs compare their values within it. Both Tools set `expr/pow/expandmaxexponent = 1` (`solver._apply_engine_settings`), so SCIP never expands
the square back into products.

The tie-breaks:

| Stage | Value |
|---|---|
| `operation_count` | orders, deposits and conversions with a non-zero amount, plus the transfers the cash rule's balances need (per currency, the moving cells less one) |
| `route_priority` | sum of the `priority` of every active funding route and buy route (lower is preferred) |
| `tie:<decision id>` | one integer stage per decision of the canonical vector, minimizing its quanta (a Rebalancer lane minimizes what its source cell sends) |

The PAC's former cascade codes (`fixed_l2`, `shortfall`, `explicit_cost`, `active_order_rows`, and the others of
`ExactObjectiveCode`) remain in the exact domain and in the `min_fragmentation` and `deployment` branches of
`references._objective_codes`. Neither branch is reachable from the wire: the PAC request accepts only
`policy: "proportional"`, the planner always builds the `primary` view, and the compiler refuses anything else.

### 5️⃣ Solve {: #solve }

`solver.solve_policy_program` runs the cascade of one model with SCIP (`ENGINE_NAME = "SCIP"`): a stage is solved, its
optimum is pinned as a hard constraint, and the next stage runs on that face. It re-arms `limits/time` before each stage
from the remaining budget. Behaviours that matter:

- **It decides nothing about proof.** It returns a candidate plus SCIP's floating facts (statuses, bounds, gaps) in
  report vocabulary (`reported_infeasible`, never `infeasibility_proven`).
- **A pin never sits below the exact value** of the best plan so far: a stage is frozen at the larger of SCIP's value
  and the exact value, plus a relative slack `STAGE_PIN_RELATIVE_SLACK = 1e-12`; an integral stage
  (`route_priority`, `operation_count`, every `tie:*`) is pinned exactly.
- **A tie-break never worsens what precedes it.** A plan found at a tie-break stage replaces the best one only if the
  stages before it are no worse in exact arithmetic.
- **A limit does not end the search.** Stage 1 holds back a reserve (10 % of the budget, capped at 3 s). When a stage
  stops on a limit with a plan, the plan is pinned and the later stages run inside the pins, each reported `unfinished`
  on the `incumbent_face`. If stage 1 stops on the clock with no plan, the reserve pays one more attempt.
- **A contradiction is flagged** as `anomaly` when the returned plan's exact value strays from a finished stage's
  reported bound beyond SCIP's tolerance (`BOUND_CHECK_TOLERANCE = 1e-6`); `proof.py` then refuses `optimal_proven`.
- **SCIP failing inside a stage** raises `SolverStageError` before any plan is held; after one, the stage reads
  `solver_error` and the result carries the warning `allocation.solver_numerical_error`.
- **The seed** of a run is set as `randomization/randomseedshift` and published among the settings of the solver
  evidence; with no seed SCIP keeps its own.
- `DEFAULT_SOLVER_TIME_BUDGET_SECONDS = 3.5` holds only for callers with no window to claim (tests, probes); the Tool
  always passes its run limit.

### 6️⃣ Seeded runs {: #seeded-runs }

Every request is planned **three times**, each run the whole single-run path with its own seed, and the merge publishes
one of them (`plan_exact_scenario`, `seed_runs.run_seeds`, `proof.merge_seeded_runs`):

- **Seeds**: three fresh random ones per request (`seed_runs.fresh_seeds`), unless the caller fixes them; in test mode
  only, `LIBREFOLIO_PLANNER_SEEDS` may fix them, or say `single` for one run with SCIP's own seed
  (`backend/app/config/planner.py`). Fewer than two seeds is one run in the caller's process, whose own proof stands.
- **Processes**: each run is a child process (forked where the platform allows it), never more at once than the usable
  CPUs. The first wave has the whole run limit; a later run starts when one ends, with the smaller of the limit and the
  time left in the window. A run past its budget and grace is stopped and counts as a run with no result, as does a run
  that crashes or has no time left to start.
- **«Impossible» needs two**: after a run answers «infeasible, proven», the next one starts even with no time left, with
  a short budget of its own, so one CPU never turns a lone «impossible» into a failure on every retry.

The merge may only downgrade a run's own verdict, never upgrade it (`merge_seeded_runs`):

1. If any run published a plan of the prudent model, only those count. The lowest first-stage value wins. If at least
   two **closed** runs agree with it (within `SEED_AGREEMENT_FACTOR` × the engine's band), the published plan is proven;
   otherwise it is published with `allocation.proof_not_confirmed` if it had proven itself.
2. Else any plan of the wide model: the lowest, never proven.
3. Else «infeasible, proven» when at least two runs say so; else «no plan» from a run that found none. A single
   «impossible» with nothing else is inconclusive and, like every run failing, raises `SeededRunsFailedError`.

A plan not proven but bounded by two runs carries a **margin** (`proof.seeded_margin`): how far below the published
plan the best plan can still be, the published value less the second-highest usable lower bound of the runs, posted up
to the currency's minor unit (`NotProvenProof.margin`).

### 7️⃣ Replay and rounding {: #replay }

`evaluate_exact_candidate` is **always on the path** and its verdict is final: SCIP's incumbent is a floating proposal,
and nothing is published until exact arithmetic has re-derived it. The replay walks the decision vector and posts the
movements to Broker × currency ledgers (`ledger.py`): funding in/out, transfers in/out, FX debit/credit, buy debit, buy
fee. Per order:

- the measure is `order_step × quanta`; for a whole-quantity capability that is the quantity and the cash is
  `quantity × execution price`; for an amount capability the cash is the amount and the quantity is
  `amount / execution price`;
- the execution price is `mid · (1 + execution_margin_rate)` for a buy (`evaluation/scenario.order_prices`);
- the fee is `financial_math.fees.calculate_fee(notional=cash, …)`; cash and fee are posted rounded.

<span id="rounding"></span>

!!! note "Rounding against the plan"

    Every posting rounds **once**, on its exact final amount, **against the plan**: a credit posts its floor and a debit
    its ceiling on the currency's minor unit (`_PLAN_ROUNDING` in `ledger.py`: `fx_credit` and `gross_sell_credit` floor;
    `buy_debit`, `buy_fee`, `sell_fee` and the two tax families ceiling). `initial_selected`, `funding_in`,
    `funding_out`, `fx_debit`, `transfer_in` and `transfer_out` are exact flows. Each adjustment lies in `[0, q)`, so
    rounding never creates value, and, since a sum of floors is at most the floor of the sum, splitting a movement never
    pays. `ledger._validate_posting` rejects a posting with the wrong rule.

One deficit is tolerated. `evaluator.rounding_top_ups` classifies a non-feasible replay: if the only violations are
`SPENDABLE_CASH_NONNEGATIVE` (and codes it explains: `FX_SOURCE_CASH`, `NO_SHORT_OR_LEVERAGE`, `ROUNDING_BOUND`) and each
negative pool is short by at most *N × minor unit* (N = the pool's postings that carry a quantum), the plan is published
with one **rounding top-up** per pool: "this Broker/currency needs D more". Anything else raises
`ExactReplayRejectedError`, which fails the run (see [Failures and the log](#failures)); messages name rules and pools,
never amounts.
Two refusals are answered «no plan» instead (`ready_no_incumbent`): the plan the solver held only for want of another
(`_refused_plan`, logged), and a plan of the wide model the replay refuses.

**The cash limits' rounding exception.** A plan of the wide model may end a cash cell beyond its limit because its
postings round against the plan. The limit is read on the cell's cash once its rounding top-ups are added
(`evaluator.cash_limit_overshoots`); a miss of at most one minor unit per rounded posting of the cell is published,
not proven (`allocation.limits_leave_no_rounding_room`), with the warning `allocation.cash_limit_exceeded_by_rounding`
on that cell (`issues.cash_limit_exceeded_by_rounding_issue`), naming the miss in the cell's currency. A larger miss, or
an Asset limit missed, is a replay refusal.

### 8️⃣ Proof {: #proof }

`proof.conclude_with_solver` is the only place that reads a proof out of one run's SCIP statuses (D-X1: SCIP searches
and its status is the proof):

| Conclusion | When |
|---|---|
| `optimal_proven` | every stage before the tie-breaks closed `optimal`, no anomaly, and the published candidate is SCIP's own; a tie-break left open does not downgrade it, and the witness names the stages that closed |
| `infeasibility_proven` | the first, still-global stage closed `infeasible`, and nothing is published; a prudent model's «infeasible» is never published as such, only the wide model's |
| `not_proven` | everything else: a limit, an anomaly, a candidate that is not SCIP's, or any plan of the wide model |

A `solver_status` proof means what SCIP means by `optimal` and `infeasible`, within the tolerances the evidence
publishes (`numerics/feastol`, `limits/gap`). The merge of the seeded runs then applies the rule of two above: a plan is
proven only when two closed runs agree, and «infeasible» needs two verdicts.

`not_proven` carries one of three reason codes: `allocation.exact_proof_not_established` (a limit or an anomaly),
`allocation.limits_leave_no_rounding_room` (a plan of the wide model), `allocation.proof_not_confirmed` (a run that proved
its plan alone).

One check stands between SCIP and `infeasibility_proven`: doing nothing is a plan too. If the exact replay accepts the
do-nothing candidate, SCIP's verdict is contradicted and `SolverInfeasibilityContradictedError` is raised, which fails the run. Rule **M20**, as the docstring of
`plan_exact_scenario` states it: without limits, doing nothing is always a valid plan, so whether the limits caused an
infeasible model is known without searching again. The test
`test_zero_plan_passes_the_replay_without_limits` (`test_pac_planner_planner.py`) pins it for the
PAC only: it replays the do-nothing plan over every case and grid variant of the PAC reference corpus. In the Rebalancer
the replay also checks `REBALANCER_NONEMPTY` (holdings worth more than zero, `evaluation/facts.py`).

**The limits on infeasible.** When a run proves the scenario infeasible and the request carries limits, the result
names every entry that carries one, one warning `allocation.bounds_unsatisfiable` per entry
(`issues.bounds_unsatisfiable_issue`); the planner keeps the same list as `PlanReport.limited_entries`. No second search
says which limit is the cause, and a search that only ran out of time (`ready_no_incumbent`) names none.

The exhaustive oracle that used to sit before SCIP is a **test instrument**
(`backend/test_scripts/test_services/_pac_exhaustive_oracle.py`); production cannot reach it.

### 9️⃣ Report {: #report }

The projection computes no economics: every figure already exists, exact, on the evaluation. Both Tools assemble one
common solution form (`planner._solution_parts`):

- `planner_report.py` builds the rows both Tools share (deposits, conversions, buy orders, ledger, rounding top-ups,
  accounting, costs, plan accounts, objectives, solver evidence, stop reason) and the PAC's own: `build_cash_rows` (its
  cash entries with a limit) and `build_exposure_rows` (exposures of the invested value, the one arithmetic in the
  projection, aggregating quantities the solve already decided).
- `rebalancer_report.py` builds the items on `R` (`build_rebalancer_asset_rows`, `build_uninvested_row`), the transfers,
  the score (`build_score`: `D`, `D/R`, `C`, `J`, the largest deviation before and after, the tie-breaks' status) and,
  for the Rebalancer, its cash items and the exposures of the whole portfolio with its cash. Since both Tools share the
  form, the PAC's solution uses these builders too.
- `plan_sequence.py` renumbers the steps in an order the balances can follow (`_executable_steps`): a plan replayed in
  its numbers never takes a balance below zero and ends at the ledger's final balances, or `PlanNotExecutableError` is
  raised.
- The tax lists are empty: no plan sells.
- `wire_numbers.py` turns an `ExactRatio` into a `finite_decimal` when it terminates in base 10 and keeps an
  `exact_ratio` otherwise: never lossy, one spelling per value.

---

## 📥 Inputs and Outputs {: #contract }

### 📨 Request {: #request }

Both requests (`schemas/pac_allocator/request.py`) are strict (extra fields refused), money and rates as decimal strings.
The common fields (`_PlannerScenarioInputBase`):

| Field | Meaning |
|---|---|
| `operation` | `"plan"` or `"preview"` |
| `snapshot`, `as_of`, `valuation_currency`, `provenance` | scenario identity, reference date, the currency in which amounts are compared, and the provenance records every fact points to |
| `assets[]` | identity, `quote` (`amount`, `currency`, `quote_base_quantity`, or `null`), optional `exposures` |
| `brokers[]` | identity, `capabilities` (`whole_quantity` with `quantity_step`, or `monetary_amount` with `order_amount_step`), `fee_schedules` (`fixed_fee`, `rate`, `variable_floor`, `variable_cap`), `conversion_mode` (`manual` or `automatic`) |
| `existing_cash[]`, `contributions[]` | what can be spent: cash on a Broker (`available`, `selected`) and new money |
| `target_weights[]` | entries of kind `asset` (`asset_id`, `weight`) or `cash` (`broker_id`, `currency`, `weight`), each with an optional `minimum` and `maximum`: an `amount` in the valuation currency or a `share` of `R` |
| `fx_rates`, `fx_spread_rate` | the one rate map and the one spread |

Per Tool:

| Field | `PacPlannerRequest` | `RebalancerPlannerRequest` |
|---|---|---|
| `policy` | `"proportional"` | `"invest_only"` |
| `target_fidelity` | `level` (`cost_aware`, `balanced`, `faithful`), `custom` (`lambda`), or `target_first` | the same |
| `funding_routes[]` | which source reaches which Broker and currency, with `priority` and an optional `transfer_cap` | absent: generated |
| `order_routes[]` | BUY only: per (Asset, Broker) `capability_id`, `priority`, `minimum_if_active`, `cap`, `execution_margin_rate`, optional `fee_schedule_id` | BUY or SELL in the type, but a validator refuses any SELL route under `invest_only` |
| `holdings[]` | absent | custody quantity, economic share, planning quantity, unit |
| `tax` | absent | `RebalancerTaxInput` (baskets, rates, regimes, carried losses, cost bases); empty under «Invest only», never read by the engine |

`conversion_mode` changes only how the plan is presented (numbered steps the user performs, or conversions the Broker
performs when the orders execute); it changes no figure. The wire is **compact**: defaults live in the schema as
`Field(default=…)`, and the normalizer and evaluator see the request with every default filled. The codecs are generated
from the Pydantic models (see [Tool plugins](../architecture/patterns/tool_plugins/index.md)).

### 📤 Result {: #result }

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
(with the fidelity as the request wrote it), `stop_reason`, `solver_evidence` and `issues`. A solution
(`PlannerPlanSolution` in `solutions.py`) has `asset_rows`, `cash_rows`, `uninvested_row`, `funding_actions`,
`conversions`, `transfers`, `order_rows`, `ledger_rows`, `rounding_top_ups`, `exposure_rows`, `accounting`, `costs`,
`plan_accounts`, `score`, four tax lists and `objectives`, with `validation="decimal_verified"`. `deployment` is always
`unavailable` (`allocation.deployment_omitted`): no second "deploy the remainder" optimization runs.

`stop_reason` is `completed` when no stage stopped on a limit, otherwise `time_limit` or `node_limit`
(`planner_report.build_stop_reason`). After a limit, how far the cascade got depends on machine speed: the plan is
valid and replayed, but it may differ on a faster machine. Since each request draws fresh seeds, two runs of the same
request are not guaranteed to publish the same plan either; the seeds of the published run are in the solver evidence.

---

## 📥 Planner Source {: #planner-source }

`POST /api/v1/portfolio/allocation-source` (`portfolio_api.py::get_portfolio_allocation_source`) serves the planner's
explicit copy actions. It is **owner-only** (the Brokers selected must be owned by the caller), read-only and answered
with `Cache-Control: no-store`. The request (`PortfolioPlannerSourceRequest`, `schemas/portfolio/planner_source.py`)
names `as_of`, `target_currency`, `requested_sections`, `broker_ids`, `asset_ids` and `fx_pairs`; sections are `assets`,
`brokers`, `holdings`, `cash_balances`, `prices`, `classifications`, `wac_contexts`, `fx_quotes` and
`current_distribution`. A broker the caller does not own gives **403** before any private read
(`portfolio_planner_source_broker_forbidden`); an unknown Asset gives **404**
(`portfolio_planner_source_asset_not_found`). It never refreshes a provider: prices are the saved ones, FX the saved
rates on or before the date.

The modules in `source/` build the sections (`entities.py`, `classifications.py`, `fx_quotes.py`, `wac.py`,
`distribution.py`, reads in `loaders.py`). The response carries no target, route or order, and every fact keeps a
`provenance_id`. In the UI each copy shows **Copied**, **Manual** or **Modified**, does not follow its source, and
pressing **Calculate plan** re-reads the copied-and-unchanged facts first (`refreshCopiedFacts` in `planner/copies.ts`).

---

## 🧮 Where Each Calculation Lives {: #math-home }

The repository rule is one implementation per financial calculation, in [`services/financial_math/`](financial_math.md);
the planner stays where it is but takes the common math from there (`.github/instructions/backend.instructions.md`,
«Financial Math — One Home»). Today:

| Calculation | Home |
|---|---|
| Orientation of a stored FX pair (`rate` or its inverse) | `financial_math/fx_rates.oriented_rate`, called by `normalize.py`, `evaluation/scenario.py`, `constraints/facts.py` and `source/wac.py` |
| Order fee `fixed + clamp(rate·notional, floor, cap)` | `financial_math/fees.calculate_fee`, called by `evaluation/economics.py` (the model's epigraph linearizes it; only the replay's value is published) |
| Largest deviation of weights from their targets | `financial_math/weights.largest_weight_deviation_at`, called by `rebalancer_report.py` |
| Position quantities and native cash of the selected Brokers | `financial_math/ledger_totals.position_quantities`, `financial_math/native_cash` (`source/loaders.py`) |
| Current distribution (valued by the portfolio engine) | `financial_math/portfolio/engine.PortfolioCalculationEngine` (`source/distribution.py`, lazy import) |
| Average cost shown in the copies | `services/portfolio/wac.compute_wac_iterative`, built on `financial_math/average_cost`, through `source/wac.py` |
| Exact rationals, quantum posting (`post_floor`, `post_ceiling`, `ceil_to_quantum_units`) | `pac_allocator/numeric.py` |
| FX: effective rate `rate·(1 − spread)`, the planning rate capped at the triangle through the valuation currency, the credit | `numeric.calculate_effective_fx_rate`, `calculate_planning_fx_rate`, `calculate_fx_credit` |
| Taxable gain and tax reserve (SELL side, unreachable) | `numeric.calculate_taxable_gain`, `calculate_tax_reserve` |
| Valuation, targets, `F`, `W`, `C`, `N`, accounting identity | `evaluation/economics.py` |
| `D` and `J` | `evaluation/facts.rebalancer_score_of` (read by the replay's objectives, the report's score, and the value «as the solver sees it», `evaluation/solver_view.py`) |
| Exposure aggregation of the report | `planner_report.build_exposure_rows`, `rebalancer_report.build_rebalancer_exposure_rows` |
| The table «Maximum acceptable cost» (`2·λ·d²/F` per level, the custom `λ` from euros) | `frontend/src/lib/features/tools/pac-allocator/planner/acceptableCost.ts`: a declared frontend exception (`@financial-math-exception`), on the preview's `total` and `fidelity_level_weights` |

The layer boundary test `test_services/test_financial_math/test_layer_boundaries.py` lists
`backend.app.services.pac_allocator` among the packages the layer must not import: the dependency runs from the planner
to `financial_math/`, never the other way.

---

## 🧯 Edge Cases {: #edge-cases }

| Situation | What the code does |
|---|---|
| No quote for an Asset | `allocation.price_missing` (`missing`) → `needs_input`; nothing is calculated |
| FX pair missing between two currencies the scenario needs | `allocation.fx_rate_missing` → `needs_input` |
| Triangle that would create money | `allocation.fx_rate_inconsistent` → `invalid` |
| Targets not summing to one, or missing | `allocation.target_total_not_one`, `target_weight_missing`; the preview still counts on neutral weights |
| A cash weight in the PAC | `pac_allocator.cash_weight_unsupported` → `unsupported` |
| A SELL route in the Rebalancer | refused at the schema: the platform answers `invalid_parameters` |
| Limits that contradict each other or today's portfolio | `allocation.bound_min_above_max`, `bounds_min_sum_exceeds_reference`, `bound_max_below_current` → `invalid`; the preview lists them in `limit_problems` |
| Funding cannot reach any Broker that buys | that cash is "trapped": in the PAC it stays outside `R`, so it does not distort the target |
| Source Broker equals destination Broker of a funding route | its decision is bounded at `0` |
| An order minimum (`minimum_if_active`) above what the cash allows | that order stays at zero: the minimum applies only to an active order |
| A limit the cash cannot meet | the prudent model reports infeasible, the wide model decides: `ready_infeasible` if SCIP proves it there, never a silent smaller order |
| Fee floor above fee cap | `allocation.fee_floor_exceeds_cap` (and `financial_math.fees.calculate_fee` raises `ValueError`) |
| Nothing worth buying | `ready_no_op` with empty action lists |
| Budget exhausted | `ready_incumbent` with `not_proven` and `stop_reason` `time_limit`/`node_limit`, or `ready_no_incumbent` when no plan was found |
| Plan leaves a pool a few minor units short after rounding | published with `rounding_top_ups` |
| Plan of the wide model misses a cash limit by its rounding | published, not proven, with `allocation.cash_limit_exceeded_by_rounding` on the cell |
| Proven infeasible with limits | `ready_infeasible`, one `allocation.bounds_unsatisfiable` per limited entry |
| Replay rejects anything else | `ExactReplayRejectedError`: the run fails (a defect, never a result); `execution_failed` on the single-run path |
| SCIP "infeasible" while do-nothing is valid | `SolverInfeasibilityContradictedError`: the run fails (float precision, e.g. amounts around ten billion units); `execution_failed` on the single-run path |
| No run of the three can be published | `SeededRunsFailedError` → `execution_failed`, retryable |

---

## 🧪 Tests {: #tests }

| Suite (under `backend/test_scripts/`) | Runner action | Covers |
|---|---|---|
| `test_schemas/test_pac_planner_schemas.py` | `schemas pac-planner` | The wire contracts, defaults, discriminators, cross-field validators |
| `test_services/test_pac_planner_exact.py`, `test_pac_planner_normalize.py`, `test_pac_planner_engine_boundaries.py` | `services pac-planner-core` | `ExactRatio` and the money formulas; the normalizer; no database import in the engine |
| `test_services/test_pac_planner_evaluator.py` | `services pac-planner-evaluator` | Policy view, evaluator, ledgers, rounding top-ups |
| `test_services/test_pac_planner_policies.py` | `services pac-planner-policies` | `constraints/`, `objectives.py`, `compiler.py` |
| `test_services/test_pac_planner_solver.py` | `services pac-planner-solver` | The lexicographic search of one run |
| `test_services/test_pac_planner_proof.py` | `services pac-planner-proof` | Proof conclusions |
| `test_services/test_pac_planner_seeds.py` | `services pac-planner-seeds` | The seeded runs and their merge |
| `test_services/test_pac_planner_cash_rule.py` | `services pac-planner-cash-rule` | The Rebalancer's cash rule |
| `test_services/test_pac_planner_cents_outside.py` | `services pac-planner-cents-outside` | Continuous money with posting reserves |
| `test_services/test_pac_planner_soundness.py` | `services pac-planner-soundness` | The distance's squares, one variable each |
| `test_services/test_pac_planner_plan_sequence.py` | `services pac-planner-sequence` | The order of the plan's steps |
| `test_services/test_pac_planner_oracle.py` | `services pac-planner-oracle` | The test-only exhaustive oracle, cross-checking SCIP and the evaluator on small domains |
| `test_services/test_pac_planner_planner.py` | `services pac-planner-service` | `plan_pac_allocation` and `plan_rebalancing` end to end, M20, the SCIP-import isolation |
| `test_services/test_pac_planner_preview.py` | `services pac-planner-preview` | The preview of both Tools |
| `test_services/test_pac_planner_reference.py` | `services pac-planner-reference` | The PAC's plans frozen before the engine became common, and the rules later plans are held to |
| `test_services/test_pac_planner_slip.py` | `services pac-planner-slip` | The PAC planned on the common engine |
| `test_services/test_pac_planner_report.py`, `test_pac_planner_wire_numbers.py` | `services pac-planner-report`, `services pac-planner-wire-numbers` | The wire projection |
| `test_api/test_pac_planner_tool_api.py` | `api pac-planner-tool` | Both services through `POST /api/v1/tools/compute`, and the failure log |
| `test_services/test_portfolio_allocation_source.py`, `test_api/test_portfolio_api.py` | | The planner source and its endpoint |
| `test_services/test_tools_registry.py` | `services tools-registry` | Tool discovery |

Run an action with `./dev.py test <category> <action>` (see the `testing-backend` skill). Shared fixtures:
`test_services/_pac_synthetic_requests.py`, `_pac_reference_values.py`, `_pac_fx_decisions.py`, and the oracle
`_pac_exhaustive_oracle.py`. Diagnostics, not tests: `diagnostics/pac_solver_robustness_probe.py`,
`diagnostics/rebalancer_seed_probe.py`, and `diagnostics/pac_reference_recorder.py`, which wrote the reference file once.
The frontend side is covered by Vitest next to the code under `frontend/src/lib/features/tools/pac-allocator/planner/`.

---

## 🔌 Extension Points {: #extension }

- **A new field on a request.** Add it to `schemas/pac_allocator/request.py` with a schema default if optional, validate
  it in `normalize.py` (register any new issue code in `issues.py` and `PlannerIssueCode`; the 79-code check will fail
  until you do), carry it in the `Exact*` records of `models.py`, then run `./dev.py api sync` for the generated codecs
  and bump the contract deliberately (the fingerprint changes).
- **A new economic rule.** Implement it once: the exact value in `evaluation/` (a general formula in `financial_math/`,
  a planner-only one in `numeric.py`), then the same rule as rows in `constraints/` or a term in `objectives.py`. The
  replay is the referee; the prudent model must hold only plans the replay accepts, the wide model every plan it could
  accept.
- **A new objective stage.** Add the code to `ExactObjectiveCode`, to `references._objective_codes`, its exact value to
  `facts.objective_value_map`, and its SCIP expression to `objectives._rebalancer_cascade`. Decide whether it is a
  tie-break (`tie_break=True`: it may stay open without downgrading the proof) and whether it is integral.
- **Sales («Invest and sell»).** Modelled but unreachable: the exact domain, the evaluator and `numeric.py` already
  carry holdings, `sell_quantum`, the SELL ledger families and the tax formulas, and the request carries `tax`. The gates
  in place today, each of which a sale must pass: the `invest_only` policy and its SELL-route validator in
  `RebalancerPlannerRequest`, `sell_context=None` in the normalizer's `build_scenario`, the `sell_quantum` decisions
  `disabled` in `evaluation/policy.py`, the SELL families outside `_MODELLED_ROUNDED_FAMILIES` in `constraints/cells.py`,
  and the empty tax lists of `planner._solution_parts`.
- **A rounding family.** Add it to `_FAMILY_DIRECTIONS`/`_PLAN_ROUNDING` in `ledger.py`, a detector in
  `constraints/cells.py` (`_ROUNDED_FAMILY_DETECTORS`), then to `_MODELLED_ROUNDED_FAMILIES` and, if it can round, to
  `posting_reserve.RESERVED_FAMILIES`, or the scenario will fail closed.
- **Timeouts.** Change `RUN_LIMIT_MS` only; every row of `plan_policy` is derived. Move extra cleanup time out of the job
  budget.

---

## 🔗 Related {: #related }

- 🧰 [Tool plugins](../architecture/patterns/tool_plugins/index.md): the generic Tool platform
- 🧮 [Financial Math Layer](financial_math.md): the one-home rule
- 📘 User manual: [PAC allocator](../../user/tools/pac-allocator/index.md),
  [Portfolio rebalancer](../../user/tools/portfolio-rebalancer/index.md)
