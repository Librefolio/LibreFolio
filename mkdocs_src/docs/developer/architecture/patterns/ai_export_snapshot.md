# 🧠 AI Export Component Runtime

AI Export builds an authenticated, factual backend snapshot and lets the frontend
compose a clipboard-ready prompt. LibreFolio does **not** call an LLM, upload the
snapshot, or choose where the user pastes it.

!!! important "One public contract: V1"

    Snapshot schema (`AI_EXPORT_SCHEMA_VERSION = 1`), public catalog, public
    Dataset/Analysis selections, instruction templates, and response contracts are
    at V1. Frontend and backend reject stale identities; there is no compatibility
    fallback, no other catalog and no other execution path. The API, diagnostic
    probes, and tests all use this component runtime.

## 🧱 Runtime Catalog

The component runtime contains:

| Domain    | Components | Registered datasets | Registered analyses | Public data | Public analyses | Page      |
| --------- | ---------: | ------------------: | ------------------: | ----------: | --------------: | --------- |
| Portfolio |         25 |                  14 |                   6 |           2 |               6 | Dashboard |
| Broker    |         20 |                  12 |                   3 |           2 |               3 | Broker    |
| Asset     |         15 |                   8 |                   2 |           2 |               2 | Asset     |
| FX        |         12 |                   8 |                   2 |           2 |               2 | FX        |
| **Total** |     **72** |              **42** |              **13** |       **8** |          **13** |           |

Components are the smallest buildable facts. Datasets can be `public` or
`internal`; visibility defaults to `internal`. The thirteen registered Analyses are
all public and may compose internal datasets. Direct requests accept only public
selection IDs.

```mermaid
flowchart LR
    S["Authoritative sources and engines"] --> C["72 granular components"]
    C --> D["42 registered datasets"]
    D --> E["8 public Export Data"]
    D --> A["13 public Analyses<br/>+ frontend contracts"]
    A --> P["Request Analysis<br/>full prompt"]
```

See [Composition & Prompt](ai_export_composition/index.md) for dependency, ordering, and
failure semantics.

## 🔄 Request Flow

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant F as AI Export frontend
    participant A as /api/v1/ai-export
    participant R as Component runtime
    participant S as Sources and engines
    participant C as Clipboard

    F->>A: GET /catalog
    A-->>F: 8 datasets + 13 analyses, V1 identities
    U->>F: Export Data or Request Analysis
    F->>A: POST /snapshot with selected V1 contract
    A->>R: Authenticated request + broker scope (owned when none is named)
    R->>S: Load authoritative resources
    S-->>R: Financial and technical facts
    R-->>A: Ordered component envelopes + manifests
    A-->>F: Strict V1 snapshot response
    F->>F: Validate, serialize, add trusted local prompt text
    F->>C: Write final text
    C-->>U: Clipboard updated
```

The backend builds one request-scoped `BuildContext`. Shared DB reports, prices,
rates, FIFO results, signal results, and component envelopes are memoized so
overlapping datasets do not repeat work.

### 🚦 One Export at a Time

An export takes several seconds of CPU on a small server, and several at once share that CPU and all end late. So
`build_snapshot()` builds in turn (`services/ai_export/turns.py`): one per process, first come first served.

1. The request is checked first (brokers, versions, applicability): a refusal never waits.
2. If another export runs, the request gives its database connection back and waits **inside the request**, up to
   90 s. After the wait its brokers are read again.
3. A page that closes gives its place back at once: a request that waits is never built, an export that runs stops.
4. An export has 90 s to end. Past that it stops the same way.
5. An export that stops is cancelled and the next one starts. Its processes are ended at once. A calculation already
   in a worker thread cannot be stopped, so for a while two may overlap.

The page waits `AI_EXPORT_TIMEOUT_MS` (90 s, `aiExportClient.ts`) for this call only. It cannot tell a wait from a
slow calculation, so after 15 s it shows one generic line.

### ⚙️ More Processes for Many Assets {: #processes }

The indicators of the held assets are most of an export's work. With five assets or more they are shared out among
processes (`components/technical_shared/series_processes.py`):

```mermaid
flowchart LR
    R["Read the rows of every asset<br/>one database turn"] --> P["One task per asset<br/>plain values, pickled"]
    P --> C["The chief<br/>imports the indicators once"]
    C --> H1["Helper"]
    C --> H2["Helper"]
    H1 --> O["Answers<br/>in the order of the assets"]
    H2 --> O
```

- **The bytes do not change.** Every process runs `compute_asset_series()`, as the server does for a page, so the
  export is the same with one process or five. A new indicator must sort any `set` of texts before it reaches its
  answer: each process orders a set its own way.
- **How many.** One helper per five assets, from two to four; fewer when the machine lacks CPUs or free memory; at most
  `LIBREFOLIO_AI_EXPORT_PROCESSES`, the server included. The server does it all with fewer than five assets, with one
  CPU, or when its CPUs are the threads of one core.
- **The processes start with the export**, while the server makes the report: starting them takes about as long. Only
  when the brokers have moved at least 5 assets: how many are held, the report says later.
- **The database is free meanwhile.** The rows are read first, in one turn; the calculation holds no connection.
- **The server works meanwhile.** It builds the sections that do not wait for the indicators, in the order of the text
  (`build_ahead.py`). The composition then asks for every section as usual and finds those ready, so the text and the
  section an error names do not change. Which sections wait is a field of
  [`ComponentSpec`](ai_export_composition/index.md), `reads_held_series`.
- **A fault costs time, never a figure.** What a process does not deliver, because it died, was too slow or ran out of
  memory, the server computes (`services/platform/calculation_pool.py`).
- **An error of one process is never an answer.** An indicator that fails is reported in its answer, but «no memory left
  here» says nothing about the data: that asset goes back to the server. So code that catches every error of a
  calculation calls `let_process_error_leave()` first (`utils/runtime/process_errors.py`).
- **The log is the server's.** The lines a process writes come back with its answers, and the server writes them in its
  own file, with the request's id.
- **Pages go first.** These processes have a lower CPU priority than the server, and end 15 s after the last export.

Only the export does this: a chart or a page asks `get_prices_bulk()`, which stays in the server.

### 📅 The Period

Before anything is built, `prepare_request()` bounds the requested period: it ends
no later than `latest_range_end()` (tomorrow, `utils/datetime_utils.py`) and starts
at most 100 calendar years before that end, never after it. Components walk the
period day by day, so an unbounded period would hold the instance.

The scope, every component, the bucket plan and the response meta
(`exported_period`, `snapshot_as_of`, the FX `history_coverage.requested_period`)
all read the bounded period. A request inside the bounds is unchanged, and no
component contract changes.

## 🧭 Ownership Boundary

| Backend owns factual meaning                                  | Frontend owns presentation          |
| ------------------------------------------------------------- | ----------------------------------- |
| Authentication and broker authorization                       | Localized labels and descriptions   |
| Component, dataset, and analysis registries                   | Analysis instructions               |
| Portfolio Engine, FIFO, FX, provider, and Signal Plugin facts | Response contracts                  |
| Required/optional composition and applicability               | User notes and response language    |
| Sampling and event-selection policies                         | Safe YAML/Markdown serialization    |
| Focused technical projection selection                        | Localized Additional Data guidance  |
| FX requested/available history coverage                       | A#/B#/F# public reference rendering |
| Dataset, technical-sampling, and event-selection manifests    | Clipboard transport                 |
| Typed failure semantics                                       | Prompt-size display                 |

Frontend code must not recalculate portfolio metrics, FIFO, FX conversions,
indicators, states, events, sampling, or event selection.

## 🏦 Broker Scope Semantics

Portfolio snapshots distinguish three Broker universes:

| Public field                      | Meaning                                                       |
| --------------------------------- | ------------------------------------------------------------- |
| `scoped_broker_count`             | Brokers selected for the calculation after access validation. |
| `position_broker_count`           | Brokers with current open positions at `snapshot_as_of`.      |
| `period_contributor_broker_count` | Brokers represented by period performance contributors.       |
| `broker_scope`                    | The scoped universe rendered as B# references.                |

A scoped Broker may have no current position. A period contributor may be
historical-only. The Entity Directory includes every scoped Broker.

### 👤 A Request Without Brokers Reads the User's Own

A Portfolio, Asset or FX request that sends no `broker_ids` is scoped to the brokers
the user owns (role owner, share above zero: the Dashboard's rule), each at the
user's share. It is never scoped to every accessible broker, which would bring in
the brokers only shared with the user.

- `BuildScope.broker_scope_source` records where the scope came from (`owned` or
  `requested`), and `asset.position_scope` says it in
  `portfolio_role.broker_scope_mode` (`OWNED_BROKERS` or `REQUESTED_BROKERS`).
- An explicit list is the user's choice and may include a shared broker.
- An empty scope means **no broker**. Every reader takes the scope's brokers through
  `scope_broker_ids` (`components/broker_scope.py`), which refuses an empty one,
  because the services below read `None` or `[]` as «every accessible broker».

### 🚫 A User Who Owns No Broker

A selection that reads brokers is refused before the build with `422
selection_not_applicable`, `reason_code` `no_owned_brokers`, and the panel says why.
These selections read brokers: every Portfolio selection, and an Asset or FX one whose
components read positions or exposure (`asset.position_and_history`,
`asset.position_review`, `fx.market_and_exposure`, `fx.exposure_impact`).

The market-only selections stay available. For a market-only analysis the snapshot
lists, in `unavailable_dataset_ids`, the suggested datasets the user cannot select,
and «Additional LibreFolio Data» leaves them out.

### 🧾 The Export Scope Fact

A Portfolio snapshot carries `export_scope` only when its brokers leave out at least
one broker the user owns (the Dashboard's rule, `getOwnedBrokers`). So the list the
Dashboard sends without a filter never produces it. It holds:

- `included_broker_ids`, named in the Entity Directory;
- `excluded_brokers`: exactly the owned brokers left out, with their names. A broker
  is filtered out to give the AI filtered data, not to hide it.

A broker only shared with the user, or owned at a zero share, is never listed as
excluded. The excluded brokers are not in the Entity Directory, whose BROKERS table
stays the legend of what the data covers. An API request may include a broker only
shared with the user.

The renderer opens every prompt of such a snapshot, analysis or Export Data, with a
fixed «Export Scope» sentence and the data serialized safely under it; without the
fact the prompt is unchanged.

!!! example "Two of three brokers"

    A user owns brokers Alpha, Beta and Gamma and exports the Portfolio filtered to
    Alpha and Beta. The snapshot carries `export_scope` with Alpha and Beta included
    and Gamma in `excluded_brokers`; the prompt opens with the «Export Scope» sentence.

## 🔐 Authentication and Failures

`GET /api/v1/ai-export/catalog` is static and user-data-free.
`POST /api/v1/ai-export/snapshot` is authenticated and read-only.

|  HTTP | Code                       | Meaning                                                                 |
| ----: | -------------------------- | ----------------------------------------------------------------------- |
| `403` | `broker_access_denied`     | Requested broker scope is not fully accessible.                         |
| `404` | `entity_not_found`         | Requested Asset, Broker, or other target does not exist.                |
| `409` | `version_mismatch`         | Catalog, selection, instruction, or response-contract identity differs. |
| `422` | `unsupported_selection`    | Dataset or analysis is unknown or belongs to another domain.            |
| `422` | `selection_not_applicable` | Runtime facts do not satisfy an analysis applicability rule.            |
| `422` | `selection_not_applicable` | `reason_code` `too_many_price_days`: the prices a required component reads exceed one request's budget. |
| `422` | `selection_not_applicable` | `reason_code` `no_owned_brokers`: the selection reads brokers, the request names none and the user owns none. |
| `503` | `snapshot_source_failure`  | A required component raised while building.                             |
| `504` | none | The export did not get its turn, or did not end, within its 90 s. A proxy that gives up answers the same status, and the page words both alike. |

Required failures fail closed. Optional failures may be omitted and remain
internally diagnosed. A successfully built empty payload is valid data, not a
source failure.

## 📦 Completeness and Size

AI Export preserves the selected scope and detail level:

- no token- or character-based truncation;
- no segmented or paginated prompt;
- no automatic detail downgrade;
- no asset or indicator removal for size reasons;
- no fallback builder;
- no LLM request.

Technical history uses deterministic density reduction rather than truncation.
Events use deterministic per-annotation selection rather than ranking. See
[Technical Sampling](ai_export_sampling.md).

Backend temporal buckets remain available for calculation and diagnostics. The
public renderer omits only rows that contain nominal bucket boundaries and no
observation, economic value, flow, P&L, extrema, reconciliation, meaningful date,
or explicit non-absence state. Observed zero values remain public. Requested,
effective, and available periods plus coverage/warnings remain visible.

General public snapshots combine the complete economic scope with focused market
context (row counts per detail in [Focused Context Policies](ai_export_sampling.md#focused-context-policies)).
Detailed public market exports retain the complete technical sampling and event policies.

General snapshots also carry dated income, concentration bases, Broker
cost/turnover, non-predictive FX conversion timing, peak-relative Drawdown,
economic FIFO summaries, allocated-vs-unallocated cost semantics, and current
Assets excluded from technical eligibility with reason codes.

Portfolio, Broker, and Asset FIFO payloads declare `cost_allocation_semantics`: lot
fees and taxes contain only costs deterministically allocated to lots. Unallocated
costs are excluded from lots and must never be read as a recorded zero: Portfolio
payloads point to the fee/tax sections, Broker payloads to the flows and
cost-efficiency evidence.

Conversely, `asset.performance` renders the zero realized P&L,
income, and fees/taxes that the Portfolio Engine omits from contribution rows
explicitly as recorded zero (`zero_semantics`). Its aggregate
`total_period_pnl_percent` is the engine's return of the asset over the scope's
brokers, the one the Dashboard shows under **Global** (4 decimals): a transfer
between two of them is in its base once. The engine gives each row's share of that base
(`new_money_base`, internal, in no answer), so no ratio of the exported figures gives it. It is `null` while `coverage.is_complete` is false: the
totals then cover only the valued brokers, and a percentage of a part would read
as the asset's.

FX snapshots may succeed with partial source history. The response keeps the
requested period and separately reports the available period, calendar-day
coverage, observed/backfilled counts, and `insufficient_source_history` warning.
A snapshot fails when no rate exists on or before the snapshot date. FX
conversion-timing evidence is a plain range position, never a percentile and never a
forecast ([FX Observed Range Position](ai_export_sampling.md#fx-observed-range-position)).

## 🗺️ Main Files

```text
backend/app/
├── api/v1/ai_export.py
├── schemas/ai_export_runtime.py
└── services/ai_export/
    ├── components/
    ├── datasets/{spec,catalog}.py
    ├── analyses/{spec,catalog}.py
    ├── dependencies.py
    ├── build_ahead.py
    ├── composer.py
    ├── runtime_service.py
    ├── turns.py
    └── temporal/

frontend/src/lib/features/ai-export/
├── AiExportMenu.svelte
├── AiExportOptionsPanel.svelte
├── catalog/
├── templates/
├── serialization/
├── aiExportClient.ts
├── aiExportClipboard.ts
├── aiExportMemory.ts
├── aiExportOptions.ts
└── ui.ts

backend/test_scripts/diagnostics/
├── ai_export_probe_app.py
└── ai_export_real_prompt_probe.py

frontend/scripts/
├── ai-export-render-prompt-probe.ts
└── run-ai-export-render-prompt-probe.mjs
```

## 🔗 Related Documentation

- [Composition & Prompt](ai_export_composition/index.md)
- [Technical Sampling](ai_export_sampling.md)
- [Probe Workflow & Review](ai_export_probe_workflow.md)
- [Signal Plugin Guide](signal_plugin_guide/index.md)
- [Registry Pattern Overview](registry_pattern.md)
