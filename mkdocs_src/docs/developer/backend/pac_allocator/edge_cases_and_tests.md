# 🧯 Planner Edge Cases, Tests and Extension Points

## 🧯 Edge Cases {: #edge-cases }

| Situation | What the code does |
|---|---|
| No quote for an Asset | `allocation.price_missing` (`missing`) → `needs_input`; nothing is calculated |
| FX pair missing between two currencies the scenario needs | `allocation.fx_rate_missing` → `needs_input` |
| Triangle that would create money | `allocation.fx_rate_inconsistent` → `invalid` |
| Targets not summing to one, or missing | `allocation.target_total_not_one`, `target_weight_missing`; the preview still counts on neutral weights |
| No selected cash and no contribution, under «Invest only» | `allocation.no_selected_funding` → `needs_input`; the Rebalancer's preview counts anyway, limits included |
| A cash weight in the PAC beside selected cash that no road takes to a purchase, with at least one Asset that has a weight | `pac_allocator.cash_weight_trapped` → `invalid`: that cash would fill the cell over its share and the plan would buy less to make up. With weights on cash alone the plan runs: it buys nothing, and the table shows the gap of a cell it cannot empty |
| A cash weight in the PAC that no selected money can reach, conversions included | `pac_allocator.cash_weight_unreachable` → `invalid`: the plan would buy more to make up |
| A weight on [all the cash](pipeline.md#all-the-cash), when every place money can be in has a weight of its own | `pac_allocator.cash_weight_unreachable` on `other_cash` → `invalid`, in both Tools (`limits.other_cash_is_unreachable`). A contribution can always stay where it is, so with one the plan runs |
| Minimums on cash entries at 0 % that together pass the maximum of all the cash | `allocation.bound_min_above_max` → `invalid`, on each of those entries and on `other_cash` |
| The whole weight on cash in the PAC | the plan deposits and buys nothing; no exposure rows |
| A SELL route under `invest_only` | refused at the schema: the platform answers `invalid_parameters` |
| A sale without its rate, regime or cost | `portfolio_rebalancer.tax_data_missing`, `allocation.wac_missing` → `needs_input` |
| A sale whose fee is more than it brings | allowed: `net_credit` is negative, the cell pays the difference and the score counts the loss; only a limit makes it worth it |
| A sale whose proceeds round down to zero | refused (`SELL_CREDIT_POSITIVE`), as a conversion that credits zero |
| Losses that cover every gain | no tax, no posting; what is left is `loss_left`, in the basket's nominal amount |
| A tax that several cells may pay | integer shares the plan chooses; another split with the same score is an equally good plan |
| The last cent of a cell that pays a tax | the prudent model keeps one minor unit where the tax can round; the [wide model](solving.md#wide-question) is asked for the plan that uses it before one is called proven |
| Money that is enough to the cent | the plan that uses it all, proven: the prudent model keeps a cent for each rounding, the [wide model](solving.md#wide-question) finds it |
| Buying and selling the same Asset | never in one plan, on any Broker (`NO_ASSET_BUY_AND_SELL`) |
| Limits that contradict each other or today's portfolio | `allocation.bound_min_above_max`, `bounds_min_sum_exceeds_reference`, `bound_max_below_current` → `invalid`; the preview lists them in `limit_problems` |
| Funding cannot reach any Broker that buys, nor (PAC) a cash with a weight | that cash is "trapped": in the PAC it stays outside `R`, so it does not distort the target, and [buys nothing](pipeline.md#idle-cash). With a weight on all the cash nothing is trapped |
| A limit only trapped cash could honour, such as a minimum on an ETF at 0 % sold where that cash is | `ready_infeasible` with `allocation.bounds_unsatisfiable` on the limit |
| A cash above its target, with nowhere free to send the excess | a fee paid from it never brings the plan nearer: the [costs count where they weigh most](pipeline.md#lost-money) |
| Source Broker equals destination Broker of a funding route | its decision is bounded at `0` |
| An order minimum (`minimum_if_active`) above what the cash allows | that order stays at zero: the minimum applies only to an active order |
| A limit the cash cannot meet | the prudent model reports infeasible, the wide model decides: `ready_infeasible` if SCIP proves it there, never a silent smaller order |
| Fee floor above fee cap | `allocation.fee_floor_exceeds_cap` (and `financial_math.fees.calculate_fee` raises `ValueError`) |
| Nothing worth buying | `ready_no_op` with empty action lists |
| Budget exhausted | `ready_incumbent` with `not_proven` and `stop_reason` `time_limit`/`node_limit`, or `ready_no_incumbent` when no plan was found |
| SCIP "infeasible" while do-nothing is valid | `SolverInfeasibilityContradictedError`: the run fails (float precision, e.g. amounts around ten billion units); `execution_failed` on the single-run path |

Rounding top-ups, cash limits missed by rounding, «infeasible» with limits and a replay that refuses a plan:
[Replay and rounding](solving.md#replay) and [Proof](solving.md#proof). A request no run can answer:
[Failures and the log](tool_envelope.md#failures).

---

## 🧪 Tests {: #tests }

| Suite (under `backend/test_scripts/`) | Runner action | Covers |
|---|---|---|
| `test_schemas/test_pac_planner_schemas.py` | `schemas pac-planner` | The wire contracts, defaults, discriminators, cross-field validators |
| `test_schemas/test_pac_planner_refusals.py` | `schemas refusals` | The rules of a result and of the source facts, broken one at a time from an accepted payload |
| `test_services/test_pac_planner_exact.py`, `test_pac_planner_normalize.py`, `test_pac_planner_engine_boundaries.py`, `test_pac_planner_model_refusals.py` | `services pac-planner-core` | `ExactRatio` and the money formulas; the normalizer; no database import in the engine; what each exact record refuses |
| `test_services/test_pac_planner_evaluator.py` | `services pac-planner-evaluator` | Policy view, evaluator, ledgers, rounding top-ups |
| `test_services/test_pac_planner_policies.py` | `services pac-planner-policies` | `constraints/`, `objectives.py`, `compiler.py` |
| `test_services/test_pac_planner_solver.py` | `services pac-planner-solver` | The lexicographic search of one run |
| `test_services/test_pac_planner_sales.py`, `test_pac_planner_sales_cash.py`, `test_pac_planner_sales_plan.py` | `services pac-planner-sales` | «Invest and sell»: every sale row of the model against the replay, the hand-computed cases, the published rows and steps |
| `test_services/test_pac_planner_taxes.py`, `test_pac_planner_taxes_model.py`, `test_pac_planner_tax_rows.py` | `services pac-planner-taxes` | The taxes of a plan: the replay on cases computed by hand, the model against it and against the oracle, the published rows |
| `test_services/test_pac_planner_properties.py` | `services pac-planner-properties` | The score over every plan of a small scenario |
| `test_services/test_pac_planner_proof.py` | `services pac-planner-proof` | Proof conclusions |
| `test_services/test_pac_planner_seeds.py` | `services pac-planner-seeds` | The seeded runs and their merge |
| `test_services/test_pac_planner_cash_rule.py` | `services pac-planner-cash-rule` | The Rebalancer's cash rule |
| `test_services/test_pac_planner_cents_outside.py` | `services pac-planner-cents-outside` | Continuous money with posting reserves |
| `test_services/test_pac_planner_soundness.py` | `services pac-planner-soundness` | The distance's squares, one variable each |
| `test_services/test_pac_planner_second_proof.py` | `services pac-planner-second-proof` | The PAC's second proof: the known false proofs, plans made worse on purpose, the time that ends, the pause |
| `test_services/test_pac_planner_wasted_fee.py` | `services pac-planner-wasted-fee` | [Money lost never comes nearer](pipeline.md#lost-money): the smallest cases, every plan of small cases of both Tools, the model against the replay |
| `test_services/test_pac_planner_plan_sequence.py` | `services pac-planner-sequence` | The order of the plan's steps |
| `test_services/test_pac_planner_oracle.py` | `services pac-planner-oracle` | The test-only exhaustive oracle, cross-checking SCIP and the evaluator on small domains |
| `test_services/test_pac_planner_planner.py` | `services pac-planner-service` | `plan_pac_allocation` and `plan_rebalancing` end to end, the do-nothing rule, the SCIP-import isolation |
| `test_services/test_pac_planner_preview.py` | `services pac-planner-preview` | The preview of both Tools |
| `test_services/test_pac_planner_reference.py` | `services pac-planner-reference` | The PAC's reference plans, frozen in a file, and the rules later plans are held to |
| `test_services/test_pac_planner_slip.py` | `services pac-planner-slip` | The PAC planned on the common engine |
| `test_services/test_pac_planner_pac_cash.py` | `services pac-planner-pac-cash` | A weight on cash in the PAC: the two refusals, the base `R`, the result rows, the preview |
| `test_services/test_pac_planner_idle_cash.py` | `services pac-planner-idle-cash` | [Idle cash buys nothing](pipeline.md#idle-cash): the limits it alone could honour, the roads, the deposits, the fee, every plan of small cases |
| `test_services/test_pac_planner_refused_plan.py` | `services pac-planner-refused-plan` | [Searching again after a refusal](solving.md#search-again): large deposits, both Tools, the wide model, a pause, no time left, a second refusal |
| `test_services/test_pac_planner_kept_cent.py` | `services pac-planner-kept-cent` | [Money that is enough to the cent](solving.md#wide-question): a purchase, an exchange, a fee, a sale, a taxed sale, at every level; the same one cent short |
| `test_services/test_pac_planner_wide_question.py` | `services pac-planner-wide-question` | [The question before «proven»](solving.md#wide-question): when it is asked, each way it ends, the threshold, the rounds, a process killed while it asks |
| `test_services/test_pac_planner_limit_margin.py` | `services pac-planner-limit-margin` | [A plan exactly on a limit](pipeline.md#exact-rows) wins at any amount: an ETF on two Brokers, a large cash, the idle cash, every plan of small cases of both Tools |
| `test_services/test_pac_planner_other_cash.py` | `services pac-planner-other-cash` | «All the cash» in both Tools: the base, the checks, the row, the preview, every plan of small cases |
| `test_services/test_pac_planner_report.py`, `test_pac_planner_wire_numbers.py` | `services pac-planner-report`, `services pac-planner-wire-numbers` | The wire projection |
| `test_api/test_pac_planner_tool_api.py` | `api pac-planner-tool` | Both services through `POST /api/v1/tools/compute`, and the failure log |
| `test_services/test_portfolio_allocation_source.py`, `test_api/test_portfolio_api.py` | `services portfolio-allocation-source`, `api portfolio` | The planner source and its endpoint |
| `test_services/test_tools_registry.py` | `services tools-registry` | Tool discovery |

Run an action with `./dev.py test <category> <action>` (see the `testing-backend` skill).

- **Shared fixtures**: `test_services/_pac_synthetic_requests.py`, `_pac_reference_values.py`, `_pac_fx_decisions.py`,
  and the oracle `_pac_exhaustive_oracle.py`.
- **Diagnostics, not tests**: `diagnostics/pac_solver_robustness_probe.py`, `diagnostics/rebalancer_seed_probe.py`, `diagnostics/rebalancer_sales_probe.py` (time, proof and memory with sales and taxes), and
  `diagnostics/pac_reference_recorder.py`, which wrote the reference file once.
- **Frontend**: Vitest next to the code under `frontend/src/lib/features/tools/pac-allocator/planner/`.

---

## 🔌 Extension Points {: #extension }

- **A new field on a request.** Add it to `schemas/pac_allocator/request.py`, with a schema default if optional.
  Validate it in the module of `normalize/` that reads that part of the request: register any new issue code in `issues.py` and `PlannerIssueCode`, or the 79-code
  check fails. Carry it in the `Exact*` records of `models/`, run `./dev.py api sync` for the generated codecs, and
  bump the contract deliberately (the fingerprint changes).
- **A new economic rule.** Implement it once: the exact value in `evaluation/` (a general formula in `financial_math/`,
  a planner-only one in `numeric.py`), then the same rule as rows in `constraints/` or a term in `objectives.py`. The
  replay is the referee: the prudent model must hold only plans the replay accepts, the wide model every plan it could
  accept.
- **A new objective stage.** Add the code to `ExactObjectiveCode` and to `references._objective_codes`, its exact value
  to `facts.objective_value_map`, and its SCIP expression to `objectives._rebalancer_cascade`. Decide whether it is a
  tie-break (`tie_break=True`: it may stay open without downgrading the proof) and whether it is integral.
- **A tax rule.** The formula goes in `financial_math/taxes.py`, who it concerns and which cell pays it in
  `evaluation/tax_lines.py`. Then the replay (`evaluation/taxes.py`) and the model (`constraints/taxes.py`) apply it: the
  model's value must be exact from above too.
- **A rounding family.** Add it to `_FAMILY_DIRECTIONS`/`_PLAN_ROUNDING` in `ledger.py` and a detector in
  `constraints/cells.py` (`_ROUNDED_FAMILY_DETECTORS`). Then add it to `_MODELLED_ROUNDED_FAMILIES` and, if it can
  round, to `posting_reserve.RESERVED_FAMILIES`, or the scenario fails closed.
- **Timeouts.** For the plan change `RUN_LIMIT_MS` only; every row of `plan_policy` is derived (see
  [time limits](tool_envelope.md#time-limits)). Move extra cleanup time out of the job budget. The preview has
  [its own limits](tool_envelope.md#preview-time-limits).
