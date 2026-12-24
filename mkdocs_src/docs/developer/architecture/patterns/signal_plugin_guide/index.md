# 📊 Signal Plugin Guide

A signal plugin is a backend technical indicator (EMA, RSI, drawdown…) of LibreFolio's schema-driven signal system.
The backend computes it for the Asset and FX charts and for AI Export; the frontend only draws it.

| | |
|---|---|
| **Base class** | `SignalPlugin` |
| **Registry** | `SignalPluginRegistry` |
| **Orchestrator** | `SignalService` |
| **Plugin folder** | `backend/app/services/signal_plugins/<name>/` — `plugin.py`, a docstring-only `__init__.py`, and its `i18n/` fragment |

---

## 📚 In this guide

- 📋 **[Plugin Contract](contract.md)** — the members a plugin declares, sessions or calendar days, presentation, statuses and the enforced status matrix.
- 💻 **[Building a Plugin](building.md)** — a complete example, folder and translations, parameter metadata, the AI Export temporal contract, and the checklist.

---

## 🏗️ Architecture

Signal plugins own indicator-specific behavior. Shared infrastructure owns data loading,
coverage policy, error isolation, annotations, and API serialization.

```mermaid
---
config:
  layout: elk
---
flowchart TB
    subgraph CHART["📈 Chart ingress"]
        CHART_UI["Frontend chart"]
        CHART_API["Asset / FX signal API"]
        CHART_ADAPTER["Asset / FX adapter"]
        CHART_UI -->|"bulk signal request"| CHART_API
        CHART_API --> CHART_ADAPTER
    end

    subgraph EXPORT["🧠 AI Export ingress"]
        EXPORT_UI["AI Export frontend"]
        SNAPSHOT_API["POST /api/v1/ai-export/snapshot"]
        SNAPSHOT_SERVICE["AiExportSnapshotService"]
        COMPOSER["Dataset / analysis Composer"]
        COMPONENT["Granular technical component"]
        EXPORT_UI -->|"typed snapshot request"| SNAPSHOT_API
        SNAPSHOT_API --> SNAPSHOT_SERVICE
        SNAPSHOT_SERVICE --> COMPOSER
        COMPOSER --> COMPONENT
    end

    subgraph PLATFORM["Signal platform"]
        CONTRACTS["📐 Canonical contracts<br/>prices · events · outputs · statuses"]
        SERVICE["🧠 SignalService<br/>plan · coverage · execute · validate · slice"]
        REGISTRY["🧩 SignalPluginRegistry<br/>discover · validate · resolve"]
        ANNOTATIONS["🎯 SignalAnnotationService<br/>crossovers · thresholds"]
        RUNTIME["🛡️ Runtime guard<br/>pandas-ta-classic + TA-Lib"]
    end

    subgraph PLUGINS["Python plugin boundary"]
        ABC["🧱 SignalPlugin ABC"]
        FAMILIES["📉 Trend · 🧭 Momentum<br/>🌊 Volatility · 📊 Volume<br/>⚠️ Risk"]
    end

    CHART_ADAPTER -->|"neutral chart price/event arrays"| SERVICE
    COMPONENT -->|"neutral component price/event arrays"| SERVICE
    CONTRACTS -->|"shared types"| SERVICE
    SERVICE -->|"resolve plugin"| REGISTRY
    SERVICE -->|"optional semantic events"| ANNOTATIONS
    RUNTIME -->|"validate numerical stack"| REGISTRY
    REGISTRY -->|"instantiate"| ABC
    ABC -->|"implementations"| FAMILIES
```

Module paths below are relative to `backend/app/services/`.

| Component | Responsibility |
|---|---|
| `signals/runtime.py` | Verify the locked `pandas-ta-classic` + TA-Lib stack at startup and reject silent fallback. |
| `signals/base.py` | Define the plugin contract and build static catalog metadata. |
| `signals/registry.py` | `SignalPluginRegistry`: validate definitions and reject duplicate codes. |
| `platform/provider_registry.py` | Discover plugin folders (shared by every plugin registry). |
| `signals/service.py` | `SignalService`, the façade: plan a batch through `prepare_plan()`, run it in one worker thread (`asyncio.to_thread`) through `execute()`, or do both with `compute()`. |
| `signals/planning.py` | `prepare_signal_plan`: validate and plan the batch before any price is read ([Planning](#planning)). |
| `signals/execution.py` | `execute_signal_plan`: run each planned computation and isolate failures, so that one never aborts the batch ([Execution](#execution)). |
| `signals/validation.py` | Normalize a plugin's output (`NaN` becomes a missing value, infinity an error), check its series count and metadata against `output_specs` and its dates against the input, rewrite an availability as unavailable or partial, and build a failure's details. |
| `signals/annotations.py` | Derive line crossovers and threshold crossings from extended canonical data, and attach them, with their warnings, to the target results (`attach_annotations`). |
| `signals/series.py` | The pure helpers that planning and execution use (list below). |
| `signals/sampling.py` | `sample_signal_result`: reduce a `SignalResult` onto the dates of a sampled series, each series by its output's `aggregation_profile` (the Asset price query and the FX endpoint use it). |
| `signals/risk_adapters.py` | The helpers the prepared-series risk plugins share (list below). |
| Chart Asset/FX adapters | Load chart-domain data, perform currency conversion, and map it into neutral points. |
| AI Export runtime/components | Compose selected datasets, share request-scoped resources, and call the same `SignalService` for curated technical components. |

??? info "What `signals/planning.py` and `signals/execution.py` do"

    - `prepare_signal_plan` validates the batch and its annotation requests (`SignalRequestValidationError`),
      resolves plugins and validates their parameters.
    - It deduplicates identical computations, sizes the history and inputs to load (`SignalExecutionPlan`), and
      records preflight failures before any price is read.
    - `execute_signal_plan`, per planned computation, derives a prepared-series plugin's input, risk metadata and
      data-quality warnings from the `SignalPreparedSeriesBundle`.
    - It then checks coverage and availability, selects the quote days, calls the plugin, and slices its visible
      output.

??? info "What `signals/series.py` and `signals/risk_adapters.py` hold"

    `signals/series.py`:

    - the calendar days loaded per warm-up session (`SESSION_WARMUP_DAY_MULTIPLIER`);
    - quote-day selection (`is_quote_day()`) and field and date coverage (`SignalInputCoverage`);
    - the input segment the data policy allows, and event filtering;
    - the availability decision and its warnings, and the check and slice of the visible output.

    `signals/risk_adapters.py`:

    - reads the prepared returns and the annualization factor from the execution context;
    - warns about mathematically undefined windows (`undefined_metric_window`), and builds a line or area output from
      its `SignalOutputSpec`.

    The rolling calculations are in `backend/app/services/risk/rolling.py`:

    - volatility, Sharpe, beta, semi-deviation and Omega, each in one vectorised pass. The last two sum each window
      afresh, so a window without a loss is an exact zero by construction;
    - the loop versions, kept as the reference that `test_risk_metrics_oracle.py` checks them against.

!!! important "Plugins do not load data"

    A signal plugin must not access the database, call providers, or know whether it was
    invoked from an Asset or FX endpoint. It receives neutral price/event arrays and
    returns canonical output.

The AI Export browser code never calculates indicators and never sends chart-computed
technical values. It calls `/ai-export/snapshot`; backend component builders own data
loading and invoke the shared signal platform. Dataset and analysis composition does
not change plugin math.

---

## 🔄 Request Lifecycle

Chart requests and AI Export components have separate adapters. They converge only at
`SignalService`.

Results live only as long as their request: `SignalService` keeps no cache and writes no
table. The chart pages hold them in a page-local `SignalResultState`, which a reload or a new
page discards, and an AI Export snapshot carries them only in the text it copies.

### 📈 Chart Asset/FX Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant C as Frontend chart
    participant A as Asset or FX adapter
    participant S as SignalService
    participant R as SignalPluginRegistry
    participant P as SignalPlugin
    participant N as SignalAnnotationService

    C->>A: Bulk signal request
    A->>S: prepare_plan(requests, context)
    loop Each requested signal
        S->>R: Resolve code and validate definition
        R-->>S: Plugin class
        S->>P: Validate params and warmup_requirement()
        P-->>S: Validated params and required history
    end
    S-->>A: Deduplicated plan and union of input needs
    A->>A: Load extended domain data once
    A->>S: execute(plan, price_points, event_points)
    loop Each planned plugin
        S->>S: Check coverage, gaps, and warm-up
        S->>P: compute(neutral points, params, context)
        P-->>S: SignalComputation
        S->>S: Validate canonical outputs and isolate failures
        S->>S: Slice to visible range and assign status
        S->>S: Keep the extended series for annotations
    end
    opt Annotation requests
        S->>N: Derive crossings and threshold events on the extended series
        N-->>S: Events within the visible range
        S->>S: Attach events and warnings to their target results
    end
    S-->>A: SignalResult[]
    A-->>C: One canonical bulk response
```

### 🧠 AI Export Component Lifecycle

```mermaid
sequenceDiagram
    autonumber
    participant F as AI Export frontend
    participant E as /ai-export/snapshot
    participant X as AiExportSnapshotService
    participant C as Composer
    participant B as Technical component builder
    participant D as Portfolio / Lots / Asset / FX sources
    participant S as SignalService
    participant R as SignalPluginRegistry
    participant P as SignalPlugin

    F->>E: Typed dataset/analysis/detail request
    E->>X: Authenticated build_snapshot()
    X->>X: Resolve v1 selection and broker scope
    X->>C: Compose required and optional datasets
    C->>B: Resolve granular components
    B->>D: Load memoized authoritative resources
    opt Selected datasets include technical components
        B->>S: prepare_plan(curated requests, context)
        S->>R: Resolve and validate plugin definitions
        R-->>S: Plugin classes
        S-->>B: Plan and required warm-up
        B->>D: Bulk-load extended neutral inputs
        B->>S: execute(plan, price_points, event_points)
        S->>P: Compute canonical outputs
        P-->>S: SignalComputation
        S-->>B: Signals, states, events, coverage
    end
    B-->>C: Validated component envelope
    C-->>X: Ordered deduplicated sections
    X-->>E: Versioned discriminated response
    E-->>F: Snapshot facts for local safe rendering
```

### 🧭 1. Planning {: #planning }

`SignalService.prepare_plan()`:

- resolves each `signal_code` through `SignalPluginRegistry`;
- validates parameters with the plugin-owned Pydantic model;
- deduplicates identical code/parameter combinations while preserving instance IDs;
- asks every plugin for its parameter-aware warm-up requirement;
- aggregates the maximum warm-up, kept apart by what the plugin counts: sessions for a
  quote-day plugin (`max_session_total_points`), calendar days otherwise
  (`max_calendar_total_points`); prepared-series plugins keep their own maximum;
- aggregates the union of required price fields/events;
- records per-instance preflight failures without aborting the remaining batch.

A preflight failure stays with its instance, but an incoherent batch stops entirely.
`prepare_signal_plan` then raises `SignalRequestValidationError`, and no instance gets a
plan or a result. The incoherent cases are:

- duplicate `instance_id` values, or duplicate annotation request keys;
- an annotation whose target (`attach_to_instance_id`) or source instance is not a
  requested signal instance;
- a `band` source naming a series that its plugin does not declare, or that is not a band;
- a scalar `signal` source naming a band series.

The chart endpoints answer it with HTTP 422, the message as `detail`. An Asset or FX request then returns no
prices either.

| Endpoint | Module |
|---|---|
| `POST /api/v1/signals/preview` | `api/v1/signals/preview.py` |
| `POST /api/v1/assets/prices/query` (the Asset price query) | `api/v1/assets/prices.py` |
| `POST /api/v1/fx/currencies/convert` (the FX endpoint) | `api/v1/fx/currencies.py` |

#### Sizing the history to load

The chart Asset/FX adapter or AI Export domain assembler uses the plan to load one
extended input range. For the plain price input, the warm-up in calendar days is
`SignalExecutionPlan.max_history_days_before_visible`: the larger of the session
warm-up times `SESSION_WARMUP_DAY_MULTIPLIER` and the calendar warm-up.

The multiplier is 2 (`signals/series.py`): a year holds about 252 sessions in 365 days, and
long holiday windows lower that further. The Asset price query, the FX endpoint, and
the AI Export FX loader all size their load with it.

!!! example "A 200-session warm-up"

    An SMA 200 needs 200 sessions before the first visible date. The plan loads 200 × 2 = 400 calendar days
    before it, enough to hold 200 sessions even across holidays.

A warm-up can also be unbounded. A plugin whose result depends on the whole past returns
`SignalWarmupRequirement(full_history=True)`, and the plan sets `requires_full_history`. The Asset price query
(`price_query.py`) then:

- extends the point-derived warm-up back to the start of the available history, but not before
  `FULL_HISTORY_LOAD_START` (1900-01-01);
- never shortens it: a warm-up that starts earlier keeps its start, and a price stored before the load start can
  only seed the fill;
- still slices to the visible range after the computation.

Underwater drawdown (`RISK_DRAWDOWN`) does so through its `full_history` parameter, on by default (the card's
**Full history** checkbox). Off, only the visible range and a minimal warm-up are loaded, so the running peak is
the window's own. AI Export ignores that setting: its drawdown context (`ai_export/components/drawdown_context.py`)
always starts from the beginning of the history.

### 🧮 2. Execution {: #execution }

The complete batch runs inside one `asyncio.to_thread(...)` call. Plugins execute
sequentially, so synchronous numerical libraries never block FastAPI's event loop.

For each plugin, the service:

1. measures field and date coverage on the calendar input;
2. applies the declared gap policy;
3. keeps only the quote days of the selected points when the plugin
   [computes on quote days](contract.md#sessions-or-calendar-days) and does not use the prepared
   series;
4. verifies minimum history and warm-up, counted on the points the plugin receives
   (sessions for a quote-day plugin);
5. calls `plugin.compute(...)`;
6. validates series shape, finite values, declared output keys, axes, units, and
   output dates against the dates the plugin received;
7. slices the extended result to the requested visible range;
8. isolates failures to that signal instance.

Coverage (`SignalInputCoverage`) is measured before step 3 and stays calendar-based,
so the UI coverage thresholds in [Status and Data Policy](contract.md#status-and-data-policy)
keep their meaning. A quote-day plugin's output is dated on sessions; the chart aligns
it by date and bridges the days without a point.

A point the plugin returns **without a value** is different: a warm-up, an undefined window, a missing reference
price. The chart renderer (`frontend/src/lib/features/signals/backendRenderer.ts`) breaks a line or area output
there, drawing each stretch between two such points as its own series, so no segment crosses a day on which
nothing was measured. Bars simply skip those points.

### 🎯 3. Annotations

Execution slices each signal's result right after validating it (step 7 above).
`execute_signal_plan` keeps the unsliced series of each `ok` or `partial` instance aside, in
`extended_series_by_instance`.

Optional annotation requests run once every planned signal has executed.
`attach_annotations` hands those extended series and the loaded prices to
`SignalAnnotationService.compute()`. Crossings are detected across the warm-up too, so a
crossover on the first visible date is still found. Only the events dated inside the
requested visible range are kept.

`attach_annotations` adds those events to their target results, merged with any
annotations the plugin itself returned, and sorted by date. Problems become
`annotation_unavailable` warnings on the target result:

- a request whose source has no usable series, such as an `unavailable` or `failed`
  instance, gets `Annotation '<key>' is unavailable`, and the others still run;
- events whose target status is not `ok` or `partial` are dropped, and the warning
  `Annotation '<key>' could not be attached` gives that status as its reason;
- if the whole annotation computation raises, every request gets the
  `Annotation '<key>' is unavailable` warning on its target, and the signal results are kept.

Supported primitives:

- line/line crossover;
- price/line crossover;
- threshold crossing;
- observed-only filtering;
- event sampling and limits.

Annotations are generic infrastructure, not plugin-specific trading advice.

---

## 🛡️ Design Rules

- Keep formulas and third-party library selection inside the plugin.
- Keep DB access, provider calls, currency conversion, and HTTP outside the plugin.
- Never compact missing dates or fields silently; dropping the carried days from a
  quote-day plugin's input is the declared contract, not compaction.
- Count a period in sessions, return observations or calendar days, and declare which
  ([Sessions or Calendar Days](contract.md#sessions-or-calendar-days)).
- Return canonical line, area, bar, or band series only.
- Use finite numeric output; `NaN` may represent warm-up gaps, infinity may not.
- Declare every output key exactly once in `output_specs`.
- Keep plugin construction argument-free and computation deterministic.
- Do not duplicate technical calculations in the frontend.
- Keep AI Export temporal classification in the plugin; keep sampling parameters and
  formula in the central temporal policy.
- Require exactly one temporal-rule match for every curated instance; no silent fallback.
- Increment `implementation_version` when numerical behavior changes:
    - changing what a plugin computes on changes its values: moving to quote days redefines its periods, so it is
      a major bump;
    - refining the input preparation or the reported provenance (such as reporting a stored weekend or holiday
      repeat as carried) is a minor one.

---

## 🔗 Related Documentation

- [Registry Pattern Overview](../registry_pattern.md)
- [Asset Plugin Guide](../asset_plugin_guide/index.md)
- [FX Plugin Guide](../fx_plugin_guide.md)
- [AI Export Overview](../ai_export_snapshot.md)
- [AI Export Composition & Prompt](../ai_export_composition/index.md)
- [AI Export Technical Sampling](../ai_export_sampling.md)
- [Technical Analysis](../../../../financial-theory/technical-analysis/index.md)
