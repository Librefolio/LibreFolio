# 🧰 Planner Tool Envelope

How the two planner services sit on the Tool platform. The generic transport (executor, worker process, codecs,
`tools.py` routes) is in [Tool plugins](../../architecture/patterns/tool_plugins/index.md).

---

## 🧰 Two services, two operations {: #tool-envelope }

`PacAllocatorTool` (`tool_plugins/pac_allocator/plugin.py`) declares two `ToolService`s on one plugin, so both share its
`contract_version` (`2.1.0`) and `implementation_version` (`2.1.5`):

| | `pac_allocator` | `portfolio_rebalancer` |
|---|---|---|
| Input | `PacPlannerRequest` | `RebalancerPlannerRequest` |
| Output | `PacToolOutput` | `RebalancerToolOutput` |
| UI | `component_key="pac-allocator"`, version `2.0.0` | `component_key="portfolio-rebalancer"`, version `1.0.0` |
| Documentation | `user/tools/pac-allocator/` | `user/tools/portfolio-rebalancer/` |

Each service answers two operations, `plan` and `preview`. Both are declared `pure`, with no deduplication, 192 KiB
of parameters and 768 KiB of result: exactly the platform's limits (see
[Supervisor and budgets](../../architecture/patterns/tool_plugins/isolated_execution.md#supervisor-and-budgets)). The
result limit is at least 3.4 times the parameter limit, because a PAC with an order for every Asset answers with about
3.4 times its request's bytes.

- **`plan`**: the optimization. Its limits come from `plan_policy(turns)`, below. It is declared **not**
  `deterministic`: every request draws fresh seeds (see [Seeded runs](solving.md#seeded-runs)). Among plans that reach
  the same score, when the tie-breaks do not settle on one, the seed picks it; the user holds no seed. In both Tools it is
  `resumable`: a plan not proven may go on for another round (see [Searching in rounds](solving.md#rounds)).
- **`preview`**: the numbers the screen shows before the calculation (see [The preview](#preview)). It runs no search
  and stays `deterministic`. It claims no engine window and declares no phases. Its limits are the same on every machine
  (see [The preview's time limits](#preview-time-limits)).

`compute` dispatches on `tool_code` and on the request's `operation`, never on the shape of the parameters.

---

## ⏱️ The plan's time limits {: #time-limits }

Only one number is a product decision: **30 s per search run** (`RUN_LIMIT_MS = 30_000`). A plan runs three searches
(`RUN_COUNT = 3`, `seed_runs.py`), never more at once than the usable CPUs. So the machine may need `T` turns
(`turns_for(usable_cpus)`, the ceiling of 3 ÷ CPUs). `plan_policy` derives every other value from `T`:

```text
engine   = T × 30 000 + (T − 1) × 5 000     the runs' window; 5 000 = RUN_GRACE_SECONDS between turns
soft     = engine + 14 000
job      = soft + output_reserve              platform default, 1 000
request  = ingress + queue + job + cleanup + response_reserve
client   = request + 6 000
```

| Usable CPUs | `T` | `engine_timeout_ms` | `soft_timeout_ms` | `job_timeout_ms` | `request_timeout_ms` | `client_timeout_ms` |
|---|---|---|---|---|---|---|
| 3 or more | 1 | 30 000 | 44 000 | 45 000 | 60 000 | 66 000 |
| 2 | 2 | 65 000 | 79 000 | 80 000 | 95 000 | 101 000 |
| 1 | 3 | 100 000 | 114 000 | 115 000 | 130 000 | 136 000 |

`queue_timeout_ms` and `cleanup_timeout_ms` are 5 000 in every row.

- **Which row.** The plugin declares the one-turn row as `operations` and the whole table as
  `operations_by_usable_cpus`. The platform picks the row once, with `operations_for` (`services/tools/catalog.py`):
  the last row whose CPU count the machine reaches.
- **Zero margin.** The margin of `request_timeout_ms` is zero: raising `queue`, `cleanup` or `job` by one millisecond
  makes the operation policy invalid. An invalid policy removes the **whole Tool** from the catalog.
- **Every round has the whole row.** After «keep searching», the soft and hard budgets start again and `_round_budget`
  claims a new window, so each open run has its 30 s once more.
- **Not measured.** The module header of `plugin.py` states the 30 s as provisional and not measured at representative
  scale.

`_round_budget` claims the engine window with `context.claim_engine_window(post_engine_reserve_ms=2_000)`. The planner
gets `solver_time_budget_seconds = min(30 s, window)`, one run's limit, and `solver_window_seconds = window`, the whole
window of the turns. The 2 s reserve is a deliberate over-reserve for the exact replay and the report.

---

## ⏲️ The preview's time limits {: #preview-time-limits }

The preview calculates for at most 4 s, and the worker may take 10 s to start before that costs it anything
(`_PREVIEW_START_MS`). `_PREVIEW_POLICY` declares, in milliseconds:

```text
soft     = engine                                                                     =  4 000
job      = start 10 000 + soft + output_reserve 1 000                                 = 15 000
request  = ingress 3 000 + queue 5 000 + job + cleanup 2 000 + response_reserve 2 000 = 27 000
client   = request + 6 000                                                            = 33 000
```

- **Why the start has its own time.** On a busy server the worker's start alone takes 2 to 4 s, at every scenario size.
  Counted inside the 4 s, it could cost even a tiny preview its figures. The rule is in
  [From when the budgets count](../../architecture/patterns/tool_plugins/isolated_execution.md#budget-start).
- **Zero margin**, as for [the plan](#time-limits): `request` is exactly the sum of its parts.

---

## 🚨 Failures and the log {: #failures }

`_log_engine_failure` logs an unexpected exception (exception class and code location only, never the message or
amounts) and re-raises it, so the platform answers `execution_failed`.

- **`reason`.** The one exception to «no message»: the message of a class in `MESSAGE_SAFE_ERRORS`, a closed list
  matched by exact type: `ExactReplayRejectedError`, `SolverStageError` and `SeededRunsFailedError`.
  `test_pac_planner_tool_api.py` scans every place that raises them.
- **`SeededRunsFailedError`** (no run of the three could be published) is answered `execution_failed` with
  `retryable=True`.

On the three-run path an exception **inside a run** never reaches `compute`. `seed_runs` catches it in the run's
process, logs its class and code site (`Planner run failed`), and counts the run as one with no result (see
[Seeded runs](solving.md#seeded-runs)).

What reaches `compute` there is an exception raised before the runs (normalizer, policy view) or
`SeededRunsFailedError`. The defects of the search (`ExactReplayRejectedError`, `SolverStageError`,
`SolverInfeasibilityContradictedError`) propagate to `compute` only on the single-run path (fewer than two seeds).

---

## 📶 Progress phases {: #progress }

`plan` declares `progress_phases=PLANNER_PHASES` (`progress.py`): `validate`, `model`, `search`, `verify`, `report`, in
that order. The planner calls `context.report_progress` before each phase (`report_phase`).

- **`search`** carries `step` and `total` over the named stages of the cascade; the canonical tie-break stages are not
  counted (`solver._run_cascade`).
- **Several runs.** `seed_runs` forwards the furthest named stage any run has started, as a step of the whole
  (turn × stages + stage).
- **The turn on the page.** `searchTurn` (`planner/policies.ts`) divides `total` by the number of named stages it knows,
  and the waiting panel says which turn of two or three it is. With one turn it says nothing. A change to the named
  stages must be made there too.
- **Several rounds.** A later round reports `search`, `verify` and `report` again, from the start.
- **Content.** A message carries a phase name and at most two counts, never a datum of the scenario.

The platform forwards the phases on `POST /api/v1/tools/compute/stream`, a stream of JSON lines ending with the result
line. The frontend reads it in `frontend/src/lib/features/tools/computeStream.ts`.

---

## 👁️ The Preview {: #preview }

`preview_pac_allocation` and `preview_rebalancing` (`pac_allocator/preview.py`) read the same request as `plan`, with
`operation: "preview"`, through the engine's own normalizer. Then they replay the **do-nothing plan** in exact
arithmetic (`evaluate_do_nothing`). No compiler, no solver, no SCIP import. A ready answer
(`result_state: "preview_ready"`) carries:

| Field | PAC | Rebalancer |
|---|---|---|
| `total` | the money of the plan, `fixed_reference`: what can reach a purchase or a cash with a weight; all the selected money with a weight on [all the cash](contract.md#other-cash) | `F`, the plan's reference |
| `items` | — | every target entry today, value and weight on `F` (Assets, every cash entry of the request, and an «other cash» item for what no entry holds; with an `other_cash` entry in the request, a cash entry at 0 % is in that item); they cover `F` whole |
| `fidelity_level_weights` | the `λ` of the three levels, from `FIDELITY_LEVEL_WEIGHTS` | the same |
| `positions` | — | every holding, by ID, with its unrealized gain in the valuation currency, before fees and taxes, or the code that says why it has none; in the answers that are not ready too |
| `limit_problems` | the limit checks that make the plan `invalid`. A cash weight the plan refuses is not among them: the preview is `invalid` too, because its total would count money the plan cannot place | the same |

Three leniencies separate it from `plan`:

- Limits that contradict each other or the portfolio do not stop it: they move from `issues` to `limit_problems`.
- Targets that do not sum to one yet are counted on equal neutral weights (`COUNTED_ANYWAY`,
  `_counted_with_neutral_weights` in `normalize/assembly.py`).
- The Rebalancer's preview counts with no money at all, «Invest only» included: its strategy is chosen after the
  targets it previews (`validate_selected_funding` in `normalize/funding.py`). The PAC's still asks for money.

A request that cannot be counted at all answers `preview_needs_input`, `preview_invalid` or `preview_unsupported` with
the normalizer's issues. The frontend builds the table «Maximum acceptable cost» from `total` and
`fidelity_level_weights` (`planner/acceptableCost.ts`); the plan reads only `λ`.
