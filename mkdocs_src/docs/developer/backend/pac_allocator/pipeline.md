# ⚙️ The Planner Pipeline {: #pipeline }

`plan_pac_allocation(request, *, checkpoint, solver_time_budget_seconds, solver_window_seconds, progress, seeds,
between_rounds)`, and `plan_rebalancing` with the same arguments, in `backend/app/services/pac_allocator/planner.py`. The search and what
follows it are in [Solving and proof](solving.md).

```mermaid
flowchart TD
    N["normalize"] -- "not ready" --> F["needs_input / invalid /<br/>unsupported result"]
    N -- "exact scenario" --> V["build_exact_policy_view"]
    V --> S["three seeded runs<br/>seed_runs.run_seeds"]
    S --> M["proof.merge_seeded_runs"]
    M --> R["published run's result"]
    M -. "not proven,<br/>a search still open" .-> Q["between_rounds:<br/>keep searching?"]
    Q -. "yes" .-> S
    Q -. "no" .-> R
```

The dotted path exists only when the caller passes `between_rounds`; the runs then work through `seed_runs.SeedRounds`
(see [Searching in rounds](solving.md#rounds)).

One **run** is the whole path below, with its own seed (`_single_run`):

```mermaid
flowchart TD
    P["prudent model<br/>compile + SCIP cascade"]
    W["wide model<br/>compile + SCIP cascade"]
    RP["exact replay<br/>+ rounding top-ups"]
    RW["exact replay, top-ups<br/>+ cash-limit notes"]
    NI["no plan:<br/>infeasible or no incumbent"]
    OK["proof + report"]

    Q["wide model:<br/>is any plan better?"]

    P -- "plan" --> RP
    RP -- "closed" --> Q --> OK
    RP -- "cut by the limit" --> OK
    P -- "reported infeasible" --> W
    P -- "no plan in time" --> NI
    W -- "plan" --> RW --> OK
    W -- "infeasible, none,<br/>or replay refuses" --> NI
```

The pipeline never raises on a planning outcome (infeasible, budget exhausted): those are results.

- **Two defects fail a run**: `ExactReplayRejectedError` and `SolverInfeasibilityContradictedError` (see
  [Replay and rounding](solving.md#replay)).
- **Three-run path.** Such a run counts as a run with no result and the merge publishes another. The request fails only
  with `SeededRunsFailedError`, when no run can be published.
- **Single-run path** (fewer than two seeds): the defects propagate to the caller.

!!! warning "No package-level export"

    Neither plan function is re-exported from `pac_allocator/__init__.py` (`__all__` is empty). The import chain
    `planner → compiler → pyscipopt` would load SCIP into every consumer of the package, so import them by module path.
    A subprocess test pins that importing the package leaves `pyscipopt` out of `sys.modules`
    (`test_pac_planner_planner.py::test_scip_import_isolation_in_subprocess`).

---

## 1️⃣ Normalize {: #normalize }

`normalize_pac_plan` and `normalize_rebalancer_plan` run `_PlannerV2Normalizer.run`, which validates in this order:
snapshot and provenance, assets, brokers, holdings (Rebalancer only), cash, contributions and funding routes, order
routes, FX rates, targets, current portfolio (Rebalancer only), FX pair closure, FX coherence. In the Rebalancer the
funding routes it validates are the generated deposits (`_rebalancer_deposits`).

Every finding is a `PlannerIssue` with a code from a closed taxonomy: 79 codes, `PlannerIssueCode` in
`schemas/pac_allocator/base.py`; a module-level check in `issues.py` fails the import if the count changes. Issues are
de-duplicated and sorted canonically (`canonicalize_issues`). The **availability** is the strongest error kind present:

| Error kind present | Availability | Result |
|---|---|---|
| `missing` | `needs_input` | `…NeedsInputResult` |
| `invalid` (no `missing`) | `invalid` | `…InvalidResult` |
| `unsupported` (neither) | `unsupported` | `…UnsupportedResult` |
| none | `ready` | the scenario is built and the search runs |

On `ready`, `build_scenario` produces the immutable `ExactPlannerScenario`:

- every decimal string becomes an `ExactRatio` (a rational on Python integers);
- fee schedules are instantiated per route currency;
- the currency minor unit is **derived from CLDR through babel** (`currency_minor_unit`), never read from the request;
- the target fidelity becomes `λ` (`exact_fidelity`): a level reads `FIDELITY_LEVEL_WEIGHTS`, a custom `λ` is taken as
  written, «Target first» has none.

Then the three **limit checks** run on the built scenario (`check_limits`, `pac_allocator/limits.py`). A minimum above
its maximum, minimums summing beyond the reference, or a maximum below today's value
(`allocation.bound_min_above_max`, `bounds_min_sum_exceeds_reference`, `bound_max_below_current`) makes the plan
`invalid`.

Checks worth knowing before touching the contracts:

- **Targets**: every Asset needs a weight, each in `[0, 1]`; the weights of every entry (Assets, cash
  entries, all the cash) sum to exactly one (`allocation.target_weight_missing`, `target_weight_out_of_range`,
  `target_total_not_one`).
- **Money to invest**: with no selected cash and no contribution at all, a plan that only buys answers
  `allocation.no_selected_funding` (`missing`, hence `needs_input`). «Invest and sell» funds itself by selling, and the
  Rebalancer's [preview](tool_envelope.md#preview) counts with no money.
- **Quote**: a missing quote is `allocation.price_missing` plus `quote_base_quantity_missing` (both `missing`, hence
  `needs_input`); a non-positive price or quote basis is `invalid` (`allocation.nonpositive_price`,
  `invalid_quote_basis`).
- **FX map**: `fx_rates` is one map keyed by an alphabetically sorted pair `"AAA/BBB"`, the value being units of `BBB`
  per unit of `AAA`. A rate must be positive, the spread must lie in `[0, 1)`. `fx_spread_rate` is one spread for the
  whole scenario, applied once to every actual conversion.
- **FX closure**: a pair is required between every referenced currency and the valuation currency, and between every
  cash-pool currency of a Broker and the quote currency of each Asset it can buy (`allocation.fx_rate_missing`).
  Conversions are always direct: no chains.
- **FX coherence** (`validate_fx_coherence`): a buy conversion whose path through the valuation currency would beat the
  direct rate is refused (`allocation.fx_rate_inconsistent`). A stored rate keeps 15 significant
  digits (ten decimals in an old row), so the check tolerates the first-order storage error of the three rates; inside
  that band the evaluator plans the conversion at the triangle (`numeric.calculate_planning_fx_rate`).
- **Current portfolio** (Rebalancer): holdings worth nothing in total are
  `portfolio_rebalancer.nonpositive_current_portfolio` (`missing`).
- **Implicit zeros**: an absent fixed fee or fee floor is zero; an absent `transfer_cap` transfers the whole selected
  amount.
- **A BUY route without a `fee_schedule_id`** pays no commission. The normalizer instantiates an implicit zero schedule
  whose id contains `~`, a character forbidden in caller ids, so ids cannot collide.

---

## 2️⃣ Policy view {: #policy-view }

`evaluation/evaluator.build_exact_policy_view(scenario, purpose="primary")` fixes the **decisions** the solver may take.
All are non-negative integers ("quanta") with finite bounds from `evaluation/bounds.py`:

| Decision id | Family | One quantum is | Upper bound |
|---|---|---|---|
| `funding:<funding_route_id>` | `funding_transfer` | the currency's minor unit | `min(transfer_cap, selected)` floored to the unit; `0` when the source Broker equals the destination Broker |
| `fx:<key>` | `fx_debit` | the source currency's minor unit | the resource bound, converted to that currency |
| `buy:<route_id>` | `buy_quantum` | the capability's `order_step` (units, or an amount) | resource bound over the execution price (whole quantity) or the resource bound (amount), capped by the route `cap` |
| `transfer:<key>` | `broker_transfer` | the currency's minor unit | the resource bound, converted to that currency (Rebalancer lanes only) |
| `sell:<route_id>` | `sell_quantum` | the capability's `order_step` | the position held on that Broker, capped by the route `cap`; the decision is open only under `invest_and_sell` |
| `tax:<key>` | `tax_share` | the currency's minor unit | the most a cell can pay of a tax that several cells may pay ([taxes](#taxes)); left out of the tie-break |

- **Resource bound**: the value already invested plus the selected funding plus a small margin, all in the valuation
  currency (`_total_resource_bound`).
- **FX decisions** are one per Broker and ordered currency pair (`reachability.fx_decision_specs`). A pair exists where
  a buy route of the Broker is quoted in the destination currency, or a cash entry of the Broker has a weight or a
  minimum in it. The source is one of that Broker's pool currencies (`buy_pool_currencies`).

The view also lists the **objectives** in order (`references._objective_codes`) and one canonical **tie-break** vector
(`canonical_tie_breaks`). Among equal plans the choice is unique when that tie-break closes; when it does not, the seed
picks among them (see [Seeded runs](solving.md#seeded-runs)).

---

## 3️⃣ Compile {: #compile }

`compile_policy_program(scenario, view, *, outer=False)` builds one SCIP model with an integer variable per decision
(bounds from the view; the Rebalancer's `broker_transfer` variables are held at zero). It adds the hard constraints of
the `constraints/` package and the objective stages of `objectives.py`. Its scope guard (`_require_supported_scope`)
accepts the PAC `proportional` policy and the Rebalancer, `primary` purpose only.

The constants are not re-derived. The compiler gets the per-Asset `target_value`, `fixed_reference`, `F` (initial
wealth), the reference `R` (`evaluation/limits.plan_reference`) and the cash targets from **one probe call** of the
public `evaluate_exact_candidate` with the do-nothing candidate. Then it resolves the limits against `R`
(`resolve_scenario_limits`).

The rows the model writes (`constraints.compile_hard_constraints`):

| Rows | Module | Meaning in the model |
|---|---|---|
| `FUNDING_WITHIN_SELECTED` | `funding.py` | the transfers out of one source do not exceed what was selected |
| `FUNDING_NO_OPPOSITE_LANES` | `funding.py` | of two opposite funding routes between two Brokers in one currency, one at most (an SOS1 constraint on their amounts) |
| `NO_SHORT_OR_LEVERAGE` (with `FX_SOURCE_CASH`) | `cells.py` | each Broker × currency cell stays non-negative |
| `FX_CREDIT_POSITIVE` | `cells.py` | an active conversion posts a non-zero credit |
| `SELL_CREDIT_POSITIVE` | `cells.py` | a sale that happens posts a non-zero credit |
| `SELL_WITHIN_INVENTORY` | `inventory.py` | the sale routes of one position together sell no more than what is held; one route alone is bounded by its variable |
| `NO_ASSET_BUY_AND_SELL` | `inventory.py` | an Asset is bought or sold, never both, over all its routes (an `asset_side` binary, only for an Asset with both sides) |
| `TAX_SHARES_COVER` | `taxes.py` | the shares of a tax add up to it, or to less than one minor unit per cell more |
| `TAX_SHARE_WITHIN_GAINS` | `taxes.py` | a Broker that withholds takes from a cell no more than the full tax of the gains it credited there |
| gains, losses and basket taxes | `taxes.py` | see [taxes](#taxes) |
| `ORDER_MIN_IF_ACTIVE` | `orders.py` | the route's measure is zero or at least its active floor (a `buy_active` or `sell_active` binary) |
| fee epigraph | `fees.py` | linearizes the fee `fixed + clamp(rate·notional, floor, cap)`; a `fee_capped` binary exists where the cap can bind |
| `FX_NO_RELAY` | `fx.py` | on a Broker, a currency either receives conversions or gives them, never both |
| `ENTRY_VALUE_WITHIN_LIMITS` | `limits.py` | the final value of an Asset, of a cash cell or of [all the cash](#all-the-cash) between its resolved limits |
| `IDLE_CASH_KEPT` (PAC) | `idle_cash.py` | [cash that reaches no target](#idle-cash) pays for no purchase |
| the cash rule (Rebalancer) | `pool.py` | see below |

Caps, quantization and disabled decisions are variable bounds. Every Big-M is derived from a route's own bounds, never
an arbitrary constant.

### 💶 Money: continuous, less a reserve per posting

The replay rounds every posting against the plan (see [Rounding](solving.md#rounding)). The model takes each
`buy_debit`, `buy_fee`, `fx_credit`, `gross_sell_credit`, `sell_fee` and tax at its exact amount less one minor unit where it can round
(`posting_reserve.posting_reserves`, `RESERVE_ENABLED = True` in both Tools). So a plan the model holds never ends a
cell short after rounding.

The modelled families are in `_MODELLED_ROUNDED_FAMILIES` (`constraints/cells.py`): all of them today. A scenario that
would post one missing from it fails closed with `LedgerPostingScopeError`.

### 🧊 Idle cash buys nothing {: #idle-cash }

In the PAC, idle cash is selected cash that reaches no target from where it is: no purchase there of an Asset with a weight,
and no route to one. It is outside `R` («trapped»). The rule: **but for the cost of its own conversions, idle cash ends the
plan as it started.** What is bought beside it, fees included, is paid by the plan's money that is there or gets there.

`evaluation/idle_cash.idle_groups` says where the rule applies. The replay (`IDLE_CASH_KEPT`) and both SCIP models read it.

- **One account per group.** Idle cells that idle money can pass between answer together, usually one Broker. Money the plan
  leaves on another Broker makes up for nothing.
- **A cell with a road for a part** holds both kinds: what the road could take is the plan's, the rest is idle.
- **A deposit** beyond what its roads can take to a target is idle too, wherever it is put.
- **Where only idle cash can be**, the model holds the purchases at zero. Elsewhere it writes one row, `idle_cash_kept:<group>`.
- **Nothing changes elsewhere**: no row in the Rebalancer, whose base is all the wealth, nor where nothing can be bought.

!!! example "A minimum on an ETF at 0 %"

    500 EUR go to Broker 1 for ETF A, the whole target. Broker 2 holds 1 000 EUR and sells only ETF B, at 0 % with a minimum of
    300 EUR.

    | Road from Broker 2 to Broker 1 | Idle | Plan |
    |---|---|---|
    | none | 1 000 | no solution: the minimum of B is named |
    | up to 200 EUR | 800 | no solution |
    | up to 700 EUR | 300 | 300 of B, 400 moved, 900 of A |
    | up to 1 000 EUR | 0 | 300 of B, 700 moved, 1 200 of A |

The rule is needed without limits too. What idle cash loses stays out of `K`, the plan's [costs](#lost-money): with a fee on
Broker 1, a little of B bought with idle cash would pass for a smaller cost, and so for a nearer plan.

### 🧾 Taxes of a plan {: #taxes }

A tax belongs to the plan, not to a sale. `evaluation/tax_lines.py` reads from the request, before any plan, which sales
meet and which cells may pay; the replay (`evaluation/taxes.py`) and the model (`constraints/taxes.py`) both use it.

1. **Foreign withholding**, first: a part of each gain, out of the sale's cell, whatever the Broker's regime.
2. **Offset**, by scope and basket. Each `administered` Broker is a scope of its own; all the `declarative` ones are one, the
   declared income. In a basket the losses of earlier years are used first, then the plan's.
3. **Domestic tax** on what is left. A gain that no basket takes is taxed whole.

| Who pays | From which cell | Posting |
|---|---|---|
| `administered` Broker | the cell of the gain; with gains in several currencies, the plan splits the tax among those cells | `broker_withheld_tax`: the money leaves |
| `declarative` Brokers | any of their cells; with more than one, the plan chooses | `self_reserved_tax`: the money stays on the account and cannot be spent |

!!! example "One basket, one loss"

    A sale gains 300 EUR, 100 EUR of losses are carried, the rate is 26 %: 200 EUR are taxable and the tax is 52 EUR.

Every tax has **one** value in the model, from below and from above. A tax above its formula would help a plan that wants less
cash, and the replay would refuse it. This is why the offset of a basket needs a binary, only where a loss can reach it, and
a sale whose sign the data do not say needs another, so that it never gains and loses at once.

### 🧭 The prudent model and the wide one {: #prudent-and-wide }

- **Prudent** (the default): every plan it holds the replay accepts, thanks to the reserves above.
- **Wide** (`outer=True`): it holds every plan the replay could accept (the reserves on the side that admits). Only its
  «infeasible» is a proof.
- The planner solves the wide model when the prudent one reports infeasible (`_single_run`), and asks it for a better plan
  before it calls one [proven](solving.md#wide-question).

### 🎯 A plan exactly on a limit {: #exact-rows }

People type round numbers, so the best plan often ends on its limit to the cent. The rows of the limits, of the idle cash and of
an Asset several routes sell keep **no margin**: they count whole steps with an exact bound (`constraints/exact_rows.py`).

SCIP lets a row be broken by a millionth of its side. Up to 1 000 000 steps that is less than one step. Above, 10 000 EUR in
cents, the row is written on **two digits**, so that its side is small again:

`value ≤ M · K + r` becomes `r − M ≤ value − M · k ≤ r`, with `k` whole and `k ≤ K`.

!!! example "20 000 EUR, of which 5 000 stay"

    At most 1 550 000 cents can be spent, the 500 EUR of the deposit included: a tolerance of a cent and a half. With packets of
    `M = 16` cents, `K = 96 875` and `r = 0`: the side is below 16 and the tolerance far below a cent. A margin of two cents
    instead would leave out the purchase that spends everything, and one share less would pass for the best plan.

A side is not the only large number. SCIP also takes a decision for whole when it is a millionth away from it, and one share can
be worth millions of steps: 534.87 EUR a share with an execution margin of 0.25 % is 21 448 287 steps beside the 400 of a cent.
So the sums of decisions, an Asset on several routes and the shares sold from one holding, are written **digit by digit** in base
1 000, as a sum in column is, with a carry from each column to the next. No number in those columns is above 1 000. The plain
sum stays beside them: it adds nothing to what they say, but without it SCIP can search for minutes and find no plan.

The taxes split among several cells are the exception. Where a tax can fall between two cents, its row asks a hair more than it:
the plan may set aside one minor unit too many, never too few.

### 🏦 The Rebalancer's cash rule

`constraints/pool.py` replaces one decision per lane. Each cash cell of a currency the lanes carry has one signed
integer `pool_net` (positive receives, negative sends); per currency the balances sum to zero, so money cannot go back
and forth.

- A cell sends at most its own money: its cash and its deposits (`pool_native`).
- A cell that receives a conversion sends nothing (`own_first`).
- The lanes' decisions are set from the balances when the candidate is read (`derive_transfer_quanta`). The exact replay
  checks the same rule as `TRANSFER_NO_RELAY`.
- The PAC has no cash rule (`create_pool_variables` returns `None`).

!!! note "The SCIP fee variable never reaches the result"

    The model may leave the fee variable above its minimum where no stage presses it down. Every fee the result shows
    comes from the exact replay (`financial_math.fees.calculate_fee`, called by `evaluation/economics.py`), not from SCIP.

---

## 4️⃣ The objective {: #objective }

Both Tools minimize one objective (`references._objective_codes`, `objectives.build_objective_cascade`). The first stage
depends on the fidelity; the tie-breaks follow, and choose only among plans no worse on what precedes them:

```mermaid
flowchart LR
    A["plan_score<br/>(a level or a custom λ)"] --> C["operation_count"]
    B["target_distance → wealth_loss<br/>(«Target first»)"] --> C
    C --> R["reserve_outside_sales<br/>(a declared tax with a choice of cells)"] --> D["route_priority"] --> E["canonical tie-breaks"]
    C --> D
```

The terms, in exact arithmetic (`evaluation/facts.rebalancer_score_of`, `evaluation/economics.py`):

| Term | Value (valuation currency) |
|---|---|
| `R` | the reference: `fixed_reference` in the PAC, `F` in the Rebalancer (`evaluation/limits.plan_reference`) |
| `F` | initial wealth: the value already invested plus the selected cash and contributions |
| `W` | final wealth: the final value of the Assets, plus every cash cell, plus the contributions no route deposited |
| `C` (`wealth_loss`) | `F − W`: fees, spreads, execution margins and rounding the plan spends |
| residual of an Asset | its final value `−` `w · R` |
| residual of a cash entry | its final cash `−` `w · R`, for every cash entry with a weight |
| `N` (`uninvested`) | `R −` the final value of the Assets `−` the final cash of the weighted cash entries |
| `D` (`target_distance`) | the sum of the squared residuals, plus `N²`; with a weighted cash entry, the [money lost counts where it weighs most](#lost-money) |
| `J` (`plan_score`) | `λ · D / R + C` |

A weighted fidelity is **one score**, `plan_score = λ·D/R + C`: the money a plan spends competes with the distance it
removes, at the rate `λ`. «Target first» minimizes `target_distance` first, then `wealth_loss`. `λ` per level is
`FIDELITY_LEVEL_WEIGHTS` in `models/targets.py`:

| Level | `λ` |
|---|---|
| `cost_aware` | 1/4 |
| `balanced` | 1 |
| `faithful` | 4 |

!!! example "One score, two plans"

    With `R` = 10 000 EUR and `balanced` (`λ` = 1): plan A leaves `D` = 40 000 and spends `C` = 2 EUR, so
    `J` = 40 000 / 10 000 + 2 = 6. Plan B reaches `D` = 10 000 but spends `C` = 5 EUR, so `J` = 1 + 5 = 6 as well: the
    tie-breaks decide. With `faithful` (`λ` = 4), A scores 18 and B scores 9: B wins.

### 💸 Money lost never comes nearer {: #lost-money }

`N` holds the money the plan loses, beside the cash it leaves. Without a weighted cash entry that is enough: paying a fee
never shortens `D`. With one it is not. A cash above its target weighs more than `N` does, so a fee paid from it would
*shorten* the distance, and the plan would split an order in two only to pay a second fee.

So the costs count as if they were still in a cash: **the one where they weigh most** (`facts._cash_distance`). `e` is the
residual of each weighted cash entry, `K` what the plan's own money lost (`limits.plan_costs`) and `H = N − K` the cash left
elsewhere. The cash part of `D` is the largest of:

| Where the costs go back | Cash part of `D` |
|---|---|
| nowhere | `Σ e² + H²` |
| to the cash left | `Σ e² + N²` |
| to one weighted cash entry `j`, each in turn | `Σ e² − e_j² + (e_j + K)² + H²` |

Losing more money only adds ways of giving it back, so `D` never goes down. `K` is `F − W` in the Rebalancer. In the PAC the
cash that reaches nothing pays its own losses, and they stay out: `K` is the «costs» of the uninvested row in both Tools.

!!! example "One purchase, or two"

    1 000 EUR on one Broker, 10 % to keep in cash, and an ETF with a maximum of 500 EUR that two routes can buy, at 5 EUR an
    order. The ETF ends 400 EUR below its 900 either way.

    | Purchases | Cash left | Costs | `D` without the rule | `D` |
    |---|---|---|---|---|
    | one | 495, 395 over its 100 | 5 | 400² + 395² + 5² = 316 050 | 400² + 400² = 320 000 |
    | two | 490, 390 over | 10 | 400² + 390² + 10² = 312 200 | 400² + 400² = 320 000 |

    Without the rule two orders look nearer. With it the two are equal, and the money lost decides: one order.

### 🏦 All the cash {: #all-the-cash }

An [`other_cash`](contract.md#other-cash) entry gives a target `G = w · R` to the cash with no target of its own
(`ExactPlannerScenario.other_cash`). In the formulas above `N − G` takes the place of `N`, and `H − G` that of `H`
(`facts._cash_distance`).

- **Alone**, with no weighted cash entry beside it, the cash part of `D` is `max(N − G, G − H)²`: money lost counts as cash
  that is missing. SCIP reads it as one variable above two linear rows, and one square.
- **In the PAC a weight here makes every selected euro the plan's** (`reachability.can_reach_target`,
  `source_reachability`): `R` is `F`, with the cash that reaches no purchase and the contributions no route takes, and
  nothing is «trapped». With limits alone `R` stays as it was.
- **A limit** (`constraints/limits._other_cash_rows`) is one row over the cells with no target and the contributions not
  deposited. In one currency it counts whole minor units, like a cell's. In several it is a sum at the official rates,
  [exact to its smallest step](#exact-rows); a maximum of zero is one row per currency.
- **Before the calculation** (`limits.py`): of the minimums inside it and its own only the larger counts in the sum, and the
  minimums inside cannot pass its maximum.

Without the entry nothing of this is in the model.

### 🔢 The distance in SCIP

In SCIP (`objectives._rebalancer_parts`), each residual goes into a variable of its own, `r = residual / √R`. One
epigraph variable per residual squares it (`squared ≥ r²`), so the distance SCIP sums is already `D/R`.

- With a weighted cash entry the cash part is one more variable, `distance_cash`, at least as large as each way of giving the
  [costs back](#lost-money): one linear row per way, over whole squares of `e`, `e + K`, `H` and `N`. Whole squares only:
  written out, `K² + 2·K·e` is not convex, and SCIP would draw false bounds on it. «Nowhere» needs no row, since `H ≤ N`.
  Without a weighted cash entry nothing of this is in the model.
- In a PAC with a weighted cash entry and cash that reaches nothing, `K` needs what that cash lost (`stuck_cash.py`):
  `max(0, T − V)`, which is not convex. Only where the plan's roads can put `V` on either side of `T`, one binary picks the
  side, with the tightest bounds the decisions give.

- The `plan_score` stage is `λ·(D/R) + C` at scale 1; the `target_distance` stage minimizes `1000·D/R`, at scale `1000/R`,
  or `D/R` at `1/R` in a PAC whose largest order counts fewer than 10 000 steps (`objectives.FINE_DISTANCE_STEPS`).
    - `D/R` alone is too small a number for SCIP's tolerance on orders of 100 000 steps: a relaxation came back too high and
      became a false lower bound (`objectives._DISTANCE_UNITS`). Nothing published carries the factor.
    - The factor makes the error rare, not impossible. A PAC that has the factor, where orders of a few thousand euros still
      met it, has a [second proof](solving.md#second-proof) too: one rule for both (`objectives.proves_distance_twice`).
    - Below that number, as with orders in whole shares, no search was seen closing on a worse plan.
- The first stage declares a `band`: one SCIP feasibility tolerance (`1e-6`) per square that adds up in the distance, times
  `λ` in `plan_score`, because SCIP may accept each square that much below the truth. The row of the costs and that binary add
  theirs (`_RebalancerParts.distance_slack`). The seeded runs compare their values
  within it.
- Both Tools set `expr/pow/expandmaxexponent = 1` (`solver._apply_engine_settings`), so SCIP never expands the square
  back into products.
- `separating/aggregation/freq = -1` switches off a SCIP separator. On large amounts traded in cents, one of its cuts asked a
  yes/no variable for at least 1.001, and the first stage closed on a plan that was not the best.
    - The Rebalancer always runs without it.
    - The PAC runs without it only when its largest order can count 100 000 steps or more (`solver.LARGE_ORDER_STEPS`). A
      step is a whole unit, or a cent when the order is placed by amount. Deposits and conversions do not count.
    - The smallest PAC this cut misled has an order of 472 000 steps, while small orders lose time without the separator:
      five ETFs on two Brokers without fees went from 0.66 to 9.2 s.
- For the square of a whole-number variable, SCIP's convex handler draws a line through two whole numbers. By rounding it can
  take the same one twice: the line then loses its variable and becomes a false bound. The PAC keeps the
  handler, but for its second proof. The Rebalancer avoids the line in two ways:
    - With a fidelity level, each residual is marked `markDoNotAggrVar`, so SCIP never replaces it with the order it depends
      on.
    - With «Target first», `nlhdlr/convex/enabled = false`. The mark would give each residual a tolerance of its own, and the
      exact check would withdraw many good proofs.

The tie-breaks:

| Stage | Value |
|---|---|
| `operation_count` | orders, deposits and conversions with a non-zero amount, plus the transfers the cash rule's balances need (per currency, the moving cells less one) |
| `reserve_outside_sales` | minor units of declared tax set aside in a cell beyond the full tax of the gains credited there, one unit per sale more (`evaluation/taxes.own_gains_limit`). The stage exists only when a declared tax can be set aside in more than one cell |
| `route_priority` | sum of the `priority` of every active funding route and buy route (lower is preferred) |
| `tie:<decision id>` | one integer stage per decision of the canonical vector, minimizing its quanta (a Rebalancer lane minimizes what its source cell sends) |

??? info "Other objective codes in the exact domain"

    `ExactObjectiveCode` also holds `fixed_l2`, `shortfall`, `explicit_cost`, `active_order_rows` and others, used by
    the `min_fragmentation` branch of `references._objective_codes`. The branch is not reachable from the wire: the PAC
    request accepts only `policy: "proportional"`, and the compiler refuses anything else.
