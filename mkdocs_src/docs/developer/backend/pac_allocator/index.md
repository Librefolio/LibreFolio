# 🧮 Planner Engine (PAC allocator and Portfolio rebalancer)

One engine serves two Tools. The **PAC allocator** plans one contribution cycle: from the cash the user chooses to
spend, the Assets they may buy, the Brokers that sell them and the target weights, it finds the orders that bring the
result closest to the target.

The **Portfolio rebalancer** does the same for a portfolio already invested. It starts from the user's holdings and
cash and plans the purchases, deposits, conversions and transfers, and with «Invest and sell» the sales too, that bring
the whole portfolio towards its targets.

Neither places an order or reads the database: each is an atomic [Tool](../../architecture/patterns/tool_plugins/index.md)
that computes a plan, a proposal to evaluate, from the scenario it is handed. What the user sees is in the user guides
([Related](#related)).

!!! info "Scope: what each Tool may do"

    - The PAC only buys: it is the engine's «Invest only» problem with no holdings (docstring of `plan_pac_allocation` in
      `planner.py`).
    - The Rebalancer has two strategies, the request's `policy`. `invest_only` buys; `invest_and_sell` may also sell a
      position, on the SELL order routes the request lists. A SELL route under `invest_only` is refused at the schema.
    - A sale needs its fiscal facts in the request (`tax`: the Asset's rate, the Broker's regime, the position's cost). The
      engine has no default for them: a missing one is `needs_input`.
    - A sale pays its taxes inside the plan: the foreign withholding, the offset of gains and losses, the domestic tax
      ([taxes of a plan](pipeline.md#taxes)). The engine knows no tax rule of any country: rates, baskets and carried
      losses are the request's.

---

## 📚 In this guide

- 🧰 **[Tool envelope](tool_envelope.md)** — the two services, the time limits, failures, progress and the preview
- ⚙️ **[Pipeline](pipeline.md)** — normalize, policy view, compile, the objective
- 🔍 **[Solving and proof](solving.md)** — the SCIP search, the seeded runs, the exact replay, the proof, the report
- 📥 **[Inputs and outputs](contract.md)** — request, result, the planner source, where each calculation lives
- 🧯 **[Edge cases and tests](edge_cases_and_tests.md)** — what the code does in rare cases, the suites, extension points

---

## 🗺️ Package Map {: #package-map }

| Path | Role |
|---|---|
| `backend/app/schemas/pac_allocator/` | The wire contracts of both Tools: `request.py` (input), `preview.py` (the preview's answers and the Tools' output unions), `results.py`, `solutions.py`, `rows.py`, `evidence.py`, `issues.py`, `exact.py`, `base.py` (shared types and the issue codes) |
| `backend/app/services/tool_plugins/pac_allocator/plugin.py` | `PacAllocatorTool`: registers the two services `pac_allocator` and `portfolio_rebalancer`, owns the time envelope and dispatches `compute` on `tool_code` and `operation` |
| `backend/app/services/pac_allocator/planner.py` | `plan_pac_allocation` and `plan_rebalancing`: one body (`_plan`, `plan_exact_scenario`), the product chosen by a `_Product`; the search, its seeded runs and the verdict on what to publish |
| `backend/app/services/pac_allocator/planner_composition.py` | What a result says on the wire: the `_Product` of each Tool, the ready, no-incumbent and failure results, the solution's rows and steps, the proof |
| `backend/app/services/pac_allocator/preview.py` | `preview_pac_allocation` and `preview_rebalancing`: the numbers shown before the calculation, without the optimizer |
| `backend/app/services/pac_allocator/normalize/`, `issues.py`, `limits.py` | Wire request → exact scenario, one module per group of rules; the closed issue taxonomy; the three limit checks before the calculation |
| `backend/app/services/pac_allocator/models/` | Exact domain records (scenario, policy view, candidate, evaluation), one module per theme; `FIDELITY_LEVEL_WEIGHTS` is in `targets.py` |
| `backend/app/services/pac_allocator/evaluation/` | The exact evaluator: policy view, bounds, reachability, economics, constraint facts, objective values, limits |
| `backend/app/services/pac_allocator/compiler.py`, `constraints/`, `objectives.py`, `posting_reserve.py` | Policy view → SCIP model: variables, hard constraints (a package, one module per family), objective stages, the rounding reserves |
| `backend/app/services/pac_allocator/solver.py` | The lexicographic SCIP search of one run |
| `backend/app/services/pac_allocator/seed_runs.py` | Three runs of one request, each with its own seed, in processes |
| `backend/app/services/pac_allocator/proof.py` | The only place that turns SCIP statuses into a proof, and that merges the seeded runs |
| `backend/app/services/pac_allocator/ledger.py`, `numeric.py` | Broker × currency postings; `ExactRatio` and the plan's exact money formulas |
| `backend/app/services/pac_allocator/planner_report.py`, `rebalancer_report.py`, `tax_report.py`, `plan_sequence.py`, `wire_numbers.py` | Exact evaluation → wire result; the order of the plan's steps; exact number → wire number |
| `backend/app/services/pac_allocator/progress.py` | The plan's phases, `PLANNER_PHASES` |
| `backend/app/services/pac_allocator/source/` | The read-only **planner source** behind the copy actions (the only part that touches the database) |
| `backend/app/api/v1/portfolio_api.py` | `POST /api/v1/portfolio/allocation-source` |
| `backend/app/api/v1/tools.py` | `POST /api/v1/tools/compute`, `POST /api/v1/tools/compute/stream`, `POST /api/v1/tools/rounds/{execution_id}`, `GET /api/v1/tools/catalog` (generic, not planner-specific) |
| `frontend/src/lib/features/tools/pac-allocator/planner/` | The planner UI of both Tools: draft, copies, request builder, preview, result views |
| `frontend/src/lib/features/tools/portfolio-rebalancer/RebalancerPlannerTool.svelte` | The Rebalancer's renderer: sets the Rebalancer profile and mounts the common planner shell |

---

## ⚖️ Two Tools, One Engine {: #two-tools }

Both services run the same normalizer, policy view, compiler, objective, solver, seeded runs, replay, proof and report
(`planner.py`, `_plan` and `plan_exact_scenario`). What differs is the request, and a few rules the normalizer and the
model apply by product (`scenario.product`, `"pac"` or `"rebalancer"`):

| | PAC allocator (`pac_allocator`) | Portfolio rebalancer (`portfolio_rebalancer`) |
|---|---|---|
| Request | `PacPlannerRequest`, `policy: "proportional"` | `RebalancerPlannerRequest`, `policy: "invest_only"` or `"invest_and_sell"` |
| Holdings | none (the scenario refuses them) | `holdings[]`, valued at the quote: `V⁰` of every Asset |
| How money moves | the `funding_routes[]` the request declares (source, Broker, currency, `priority`, `transfer_cap`) | generated by the normalizer: a **deposit** from every contribution to every Broker with a buy route (`_rebalancer_deposits`), and a **transfer lane** between every ordered pair of the active Brokers that have a route, selected cash or a cash entry, in every currency of their cash, the contributions, the quotes of their routes or their cash entries (`_rebalancer_lanes`) |
| Cash entries in `target_weights` | a weight and limits; a weighted cash entry is a term of the distance. A weight no money can honour is refused ([edge cases](edge_cases_and_tests.md)) | the same, with nothing to refuse: the lanes reach every cell |
| The reference `R` | `fixed_reference`: the cash its routes can bring to a purchase or to a weighted cash entry (`reachability.can_reach_target`) | `F`: the whole wealth that enters the plan, holdings plus selected cash and contributions |
| The cash rule in SCIP | none: one decision per funding route | `constraints/pool.py`: one signed balance per cash cell, the lanes held at zero and derived from the balances |
| Solution | `PacPlanSolution`: `transfers` and the four tax lists always empty, `cash_rows` hold an item on `R` for every entry with a weight and the value and limits of the others, exposures on the invested value | `RebalancerPlanSolution`: transfers, cash items on `F`, exposures of the whole portfolio with its cash |
| «No operation» | no order, no deposit, no conversion | the same, and no transfer either |

Everything else in the request is common to both Tools ([Request](contract.md#request)).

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
  hold when it runs.
- **The guard.** `backend/test_scripts/test_services/test_pac_planner_engine_boundaries.py` parses every engine module
  (everything under `pac_allocator/` except `source/`, and the Tool plugin). It fails if one imports
  `pac_allocator.source`, `sqlalchemy`, `sqlmodel` or `backend.app.db`.
- **The database is read only by the source.** Filling the draft from the user's own data is a separate, explicit step
  before the calculation (see [Planner Source](contract.md#planner-source)).

!!! note "The browser computes no result"

    The request builder (`planner/request.ts`) checks shape and same-unit problems only. Every economic rule
    (reachability, fees, FX closure, minimums, feasibility) stays in the backend, and the backend answers a missing price
    or rate with `needs_input`. The one declared exception is the table «Maximum acceptable cost»
    (see [Where each calculation lives](contract.md#math-home)).

---

## 🔗 Related {: #related }

- 🧰 [Tool plugins](../../architecture/patterns/tool_plugins/index.md): the generic Tool platform
- 🧮 [Financial Math Layer](../financial_math/index.md): the one-home rule
- 📘 User manual: [PAC allocator](../../../user/tools/pac-allocator/index.md),
  [Portfolio rebalancer](../../../user/tools/portfolio-rebalancer/index.md)
