# 📊 Lots Analysis Service

`backend/app/services/portfolio/lots_analysis_service.py` is the orchestration layer behind
`POST /portfolio/lots/analysis`. Its frontend consumer is `LotsAnalysisPanel.svelte`.

It loads the asset's data once, runs the [FIFO Lot Engine](../fifo_lot_engine/index.md) once per matching method asked
— FIFO, LIFO or both — and turns the engine output into `LotsAnalysisMethodsResponse`:

- values converted into the report currency;
- valuations from the unified price resolver, on the `quote_base_quantity` axis;
- lot and event histories, average-cost (WAC) lines, income and cost allocation;
- valuation at cost on the days the asset has no price yet.

```mermaid
flowchart LR
  D[read_lots_rows<br/>once for every asset] --> L[_build_inputs<br/>per asset]
  L --> R[_replay<br/>per method]
  R --> F[one FX load]
  F --> C[common parts<br/>once]
  F --> M[one block<br/>per method]
```

---

## 🗂️ Where the Code Lives {: #code-layout }

The service keeps the orchestration and the database reads:

- `get_lots_analysis_methods()`, the API's entry, and `get_assets_lots_analysis_methods()`, the same for several assets,
  with `read_lots_rows()`, `_build_inputs()`, `_answer()` and `LotsCalculation` (`replays()`, `derive()`) (see
  [Processing Pipeline](pipeline.md));
- `get_lots_analysis()`, one method read flat, for Python callers (see [Response Shape](api.md#response-shape));
- the response builders: lot summaries (`_build_lot_summaries()`), Gantt segments (`_build_gantt_segments()`), event
  rows (`_build_lot_event_rows()`);
- the data-quality report (`_build_data_quality_report()`, `_report_gaps()`).

The pure math lives in the [financial math layer](../../financial_math/index.md), as functions of
`backend/app/services/financial_math/lots/` that take every input as an argument:

| Module | What it holds |
|--------|---------------|
| `prices.py` | `opening_reference_price()`, a lot's reference price at its opening (see [Reference Price](prices.md#reference-price)); `last_day_without_observation()`, the last day valued at cost, found by bisection (see [Estimated-at-Cost Fallback](estimated-at-cost.md)) |
| `conversions.py` | `FxRateResolver` and its `read_only_copy()`; `convert_closure()` → `ConvertedClosure` and `need_closure_rates()`; the needs of each view: `collect_fx_needs()`, `needs_market_series()`, `unconvertible_ids()` (see [FX Conversion](fx-conversion.md)) |
| `economic_events.py` | The engine's income and FEE / TAX inputs (`build_income_economic_events()`, `build_cost_economic_events()`, `build_engine_transactions()`), their outputs (`extract_income_outputs()`, `extract_cost_outputs()`), `WithheldEconomics` / `withheld_economics()`, `map_economic_groups()` (see [Economic Stage](economics.md)) |
| `histories.py` | The value, return and market price histories, their per-day snapshot helpers, `lot_history_end_date()`, `known_realized_pnl()`, `known_cumulative_proceeds()` (see [History Builders](histories.md)) |
| `change_days.py` | `lot_change_days()`, `analysis_event_dates()`, `history_steps()`, `DayRange`, `price_candidate_days()` (see [Change Days](change-days.md)) |
| `summary.py` | A lot's figures: `residual_cost()` (also the AI Export's `lot_residual_cost_basis()`), `lot_value()`, `lot_summary_figures()` → `LotSummaryFigures`, which `_build_lot_summaries()` maps |
| `average_cost_lines.py` | `ALL_BROKERS`, `build_broker_wac_history()`, `build_cumulative_wac_history()`, `average_cost_points()` (see [WAC Lines](histories.md#wac-lines)) |
| `scope_boundary.py` | `read_transfers_at_scope_boundary()`, `read_arrivals_at_scope_boundary()` (see [Transfers Across the Scope's Edge](transfers.md#scope-edge-transfers)) |
| `ownership.py` | The replay read at the owner's share: `shared_engine_result()`, `shared_economic_events()` (see [At the owner's share](pipeline.md#owner-share)) |

- `FxRateResolver.load()` is the package's only async step and its only I/O: one `unit_rate_steps()` call for the
  rates asked since the previous load.
- The replay is in `financial_math/fifo/` ([FIFO Lot Engine](../fifo_lot_engine/index.md)); the daily marks are in
  `financial_math/price_marks.py` ([Price Resolver](../price_resolver.md)).
- The functions of `lots/` and the service's sync builders are tested by `./dev.py test services lots-analysis-pure`.

---

## 📚 Sub-pages

- 🔌 **[API Contract](api.md)** — endpoint, request, analysis types, response shape, lot selection
- ⚙️ **[Processing Pipeline](pipeline.md)** — load and derive, two methods on one load, owner's share, a failed replay
- 🚚 **[Transfers](transfers.md)** — a leg at the scope's edge, units in transit at the end, a same-day move
- 💱 **[FX Conversion](fx-conversion.md)** — the rate resolver, no native fallback, closures leg by leg
- 🧭 **[Unified Price Resolver](prices.md)** — daily marks, reference price, the `quote_base_quantity` scale
- 🧮 **[Estimated-at-Cost Fallback](estimated-at-cost.md)** — the days before the first observation
- 💸 **[Economic Stage](economics.md)** — income, FEE / TAX, net metrics, orphans, degraded pools
- 🕰️ **[History Builders](histories.md)** — the builders and the WAC lines
- 📆 **[Change Days](change-days.md)** — the days a daily series can change on, and the steps

---

## 🔗 Related

- 🧬 **[FIFO Lot Engine](../fifo_lot_engine/index.md)** — the pure event-sourced lot core
- 🧮 **[Financial Math Layer](../../financial_math/index.md)** — the layer `financial_math/lots/` belongs to
- ⚖️ **[WAC & Cost Basis](../wac/index.md)** — the average-cost function behind the WAC lines
- 📖 **[FIFO Lot Analysis Theory](../../../../financial-theory/technical-analysis/performance-metrics/fifo-engine/fifo-lot-analysis/index.md)** — the financial meaning of lot metrics
- 🖥️ **[Lots Analysis Frontend](../../../frontend/components/features/lots-analysis/index.md)** — `LotsAnalysisPanel` and its charts and tables
