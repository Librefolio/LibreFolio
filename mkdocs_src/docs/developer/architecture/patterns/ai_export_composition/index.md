# 🧩 AI Export Composition and Prompt

AI Export builds a snapshot from small factual units — components, grouped into datasets, grouped into analyses — and
the frontend renders it as a prompt. There are no monolithic profiles or domain assemblers: `runtime_service.py`,
`Composer`, `BuildContext`, and the component/dataset/analysis registries are the only executable snapshot pipeline.

## 🧱 ComponentSpec

A `ComponentSpec` is the smallest declarative runtime unit. It defines:

- stable `component_id` and implementation `version`;
- independent `schema_id` and `schema_version`;
- applicable domain;
- strict Pydantic `output_model`;
- sync or async builder;
- required component dependencies;
- period behavior and optional temporal aggregator metadata.

The version is the implementation's:

- it moves when the builder or payload changes (a field added or made nullable, a flag computed differently), not when
  new values reach an unchanged builder;
- it moves at most once (+1) per release (devWiki: `decisions/ai-export-version-bump-once-per-release`);
- a bump updates together the `ComponentSpec`, its frozen placeholder in `components/catalog.py` (checked at import)
  and [`COMPACT_COMPONENT_VERSIONS`](snapshot_tables.md#snapshot-data-tables), or the component silently falls back to
  YAML.

Dependencies are always required for the dependent component itself. Whether a top-level failure is fatal depends on
whether the dataset requested that component as required or optional.

```mermaid
flowchart LR
    R["Raw sources and engines"] --> A["Resource cache"]
    A --> C1["Component A"]
    A --> C2["Component B"]
    C1 --> C3["Dependent component C"]
    C2 --> C3
    C3 --> E["Validated SectionEnvelope"]
```

Every envelope carries `component_id`, component version, schema identity/version, and a JSON-safe payload.

## ♻️ BuildContext and Resource Memoization

One `BuildContext` exists per snapshot request. It owns two separate caches:

1. **Component cache** — each component builds at most once, including shared dependencies.
2. **Typed resource cache** — raw reports, price/rate series, lots, and signal bundles are shared by builders but never
   serialized as sections.

Successes and failures are memoized. DB-backed resources use one request-scoped, re-entrant-per-task lock because all
builders share one `AsyncSession`.

The context also records price sampling, per-indicator sampling, event-selection usage, and internal
optional-component diagnostics.

## 📚 DatasetSpec, Visibility, and Public Composition

A `DatasetSpec` declares:

- domain, stable identity, version, i18n keys, icon, and applicable pages;
- required and optional component IDs;
- exact `section_order`;
- technical prerequisites and period semantics;
- supported detail levels;
- direct-selection visibility (`public` or `internal`, default internal).

### 🌐 The Public Catalog

The runtime registry contains 42 datasets. The public catalog exposes only:

| Domain    | General                          | Detailed                  |
| --------- | -------------------------------- | ------------------------- |
| Portfolio | `portfolio.overview_and_history` | `portfolio.asset_history` |
| Broker    | `broker.overview_and_history`    | `broker.asset_history`    |
| Asset     | `asset.position_and_history`     | `asset.market_history`    |
| FX        | `fx.market_and_exposure`         | `fx.market_history`       |

Granular datasets, including `*.all_data`, are internal composition blocks. The catalog filters them out, and a direct
request using their IDs fails closed as an unsupported selection.

### 🧩 The `*.all_data` Unions

The four `*.all_data` datasets are computed internal unions, not special builders. The union:

- deduplicates by component ID;
- keeps a component required if any source dataset requires it;
- keeps it optional only when every source treats it as optional;
- uses canonical component-registry order.

Each union is composed only from its domain's canonical complete datasets:

| all_data             | Source datasets                                        | Derived contexts excluded                                                                                         |
| -------------------- | ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| `portfolio.all_data` | `overview`, `performance_flows`, `technical`, `fifo`   | `technical_summary`, `asset_snapshot`, `asset_comparison`, `drawdown_context`, `income_evidence`                  |
| `broker.all_data`    | `overview`, `performance_flows`, `technical`, `fifo`   | `technical_summary`, `asset_comparison`, `drawdown_context`, `concentration_evidence`, `cost_efficiency_evidence` |
| `asset.all_data`     | `overview`, `position_performance`, `market_technical` | `position_context`, `drawdown_context`                                                                            |
| `fx.all_data`        | `overview`, `market_technical`, `direct_exposure`      | `market_context`, `conversion_timing_context`                                                                     |

Focused semantic datasets such as `portfolio.asset_comparison` and `fx.market_context` are internal projections
([Focused Technical Projections](technical_projections.md)). Derived context and task-specific evidence datasets stay
opt-in and out of `*.all_data`: they are projections or targeted evidence for one analysis, and bundling them would
duplicate facts the complete series already carries.

### 🏦 Broker Provenance and the Amounts Basis

Every dataset of the broker domain, public or internal, requires `broker.provenance` as its last section. It carries
the user's role, the owner's stake and the amounts basis (`whole_broker`), so any export of a broker states them. The
composer keeps one copy when several datasets of one request ask for it.

Two fields state which amounts a number is, so the AI does not apply a share twice:

| Field | Value | Meaning |
| --- | --- | --- |
| `ownership.amounts_basis` of `broker.provenance` | always `whole_broker` | the broker's full amounts, as on the broker page, whatever the role; an owner's part is one multiplication away (`owner_stake_ratio`); an editor or a viewer has no stake to apply |
| `amounts_basis` of `broker.concentration_comparison` (inside `broker.concentration_evidence`, version 3) | always `owned_brokers_whole` | the portfolio side is the brokers the user owns, each counted whole on both sides; not the Dashboard's portfolio, where an owner's share reduces each broker |

On a broker the user does not own, the comparison is unavailable with `reason_code` `broker_not_owned`: that broker is
no part of the user's portfolio.

## 🧭 Public Analysis Dataset Bindings

Required datasets fail closed; optional components inside general snapshots degrade independently. Fiscal analyses add
the internal full-FIFO dataset.

| Analysis                               | Required datasets                               | Additional public export     |
| -------------------------------------- | ----------------------------------------------- | ---------------------------- |
| `portfolio.pac_planning`               | `portfolio.overview_and_history`                | `portfolio.asset_history`    |
| `portfolio.rebalancing`                | `portfolio.overview_and_history`                | `portfolio.asset_history`    |
| `portfolio.performance_market_drivers` | `portfolio.overview_and_history`                | `portfolio.asset_history`    |
| `portfolio.fiscal_lots`                | general + internal full FIFO                    | none                         |
| `portfolio.protection_strategies`      | general + internal risk evidence                | `portfolio.asset_history`    |
| `portfolio.market_regime`              | general + internal risk and volatility evidence | `portfolio.asset_history`    |
| `broker.review`                        | `broker.overview_and_history`                   | `broker.asset_history`       |
| `broker.performance_market_drivers`    | `broker.overview_and_history`                   | `broker.asset_history`       |
| `broker.fiscal_lots`                   | general + internal full FIFO                    | none                         |
| `asset.position_review`                | `asset.position_and_history`                    | `asset.market_history`       |
| `asset.market_analysis`                | `asset.market_history`                          | `asset.position_and_history` |
| `fx.pair_analysis`                     | `fx.market_history`                             | `fx.market_and_exposure`     |
| `fx.exposure_impact`                   | `fx.market_and_exposure`                        | `fx.market_history`          |

The risk and volatility evidence are described in [Drawdown and Risk Evidence](risk_evidence.md).

Three shared rules shape the tasks (`templates/sharedInstructions.ts`, `templates/responseContracts.ts`):

- **Scenario Thesis.** Forward-looking tasks give every material scenario its horizon, supplied evidence, assumptions,
  expected mechanism, trade-offs, trigger and invalidation conditions, and missing user decisions, and keep it
  conditional.
- **Market drivers.** Market-driver analyses require dated per-Asset research and causal confidence labels, exactly
  `supported`, `plausible`, `inferred`, `speculative`, or `unexplained`.
- **Fiscal.** Fiscal analyses separate economic FIFO evidence from jurisdiction-dependent legal tax treatment.

The Scenario Thesis response-contract section is mandatory for PAC Planning, Rebalancing, and both Capital-Loss Offset
analyses; the other analyses apply the shared rule only when they introduce conditional future paths.

When the receiving AI has no web access, it must state that the research could not be completed and never fabricate
sources.

### 📅 PAC Planning Contract

PAC Planning uses supplied facts first and asks only for missing user inputs that materially change the scenarios.
Questions are grouped into capital/cadence, goals/horizon, risk preferences, and operational constraints, with
indispensable answers separated from optional refinements.

- The prompt may provide conditional scenarios before optional answers exist.
- It never invents budget, targets, risk tolerance, liquidity needs, exclusions, or operating constraints.
- Portfolio/Asset Drawdown, trend, momentum, volatility, and events are historical subordinate evidence, not forecasts
  or standalone purchase signals.

Its timing gate compares immediate and staged deployment:

- Conditional waiting is allowed only when the supplied evidence shows a broad, persistent decline across the
  Portfolio, never isolated Asset weakness or a single indicator.
- Waiting must state the evidence, horizon, trigger, and invalidation conditions.
- The AI asks for the user's timing preference before choosing a concrete path and presents two or three conditional
  scenarios when feasible.

### 🧾 Capital-Loss Offset Contract

Portfolio and Broker fiscal-lot analyses explore how available or expiring tax losses might offset legally eligible
gains. Before proposing paths, the prompt asks for:

- country of tax residence or jurisdiction, tax regime, and account/wrapper;
- official tax-loss inventory, such as the Italian `cassetto fiscale`;
- original, remaining, used/reserved, and expiring amounts by legal category;
- origin and expiry dates, offset order, limits, and eligible gain categories;
- whether balances span Brokers/accounts and can legally be pooled or transferred;
- expected gains, intended disposals, exposure constraints, liquidity, and costs.

LibreFolio FIFO rows remain economic evidence, not legal tax lots. The response compares no-action, eligible-gain
realization, staged realization/rebalancing, and loss-harvesting paths only when relevant. Every path stays
conditional, shows expiry windows and portfolio trade-offs, and never recommends a transaction solely for tax reasons.

## 🧠 AnalysisSpec

An `AnalysisSpec` declares required and optional datasets, applicable pages, applicability code, and frontend contract
identities:

- instruction template ID/version;
- response contract ID/version;
- user-note support;
- structured recommendations for additional public datasets;
- the tools and analyses it points to (`suggested_tools`, `suggested_analyses`) and `requires_acceptance`, described in
  [Exact Prompt Order](prompt_order.md).

Each additional-export recommendation declares a dataset ID, localized reason key, recommended period/detail, and
required/optional necessity. The backend owns the selection contract; the frontend resolves the public label and
localized UI path ([Localized Additional Data Guidance](snapshot_tables.md#localized-additional-data-guidance)).

## 🧮 Composer Ordering and Deduplication

Composition is deterministic:

1. required datasets in analysis declaration order;
2. optional datasets in analysis declaration order;
3. each dataset's components in `section_order`;
4. shared envelopes deduplicated by `(component_id, component_version)`;
5. first occurrence wins.

For a direct dataset export, only that dataset is composed. For an analysis, the composer returns the ordered union of
every used dataset. No token budget, payload size, or heuristic relevance rule changes this order.

## 🗺️ Applicability

| UI page   | Runtime page slug | Domain    | Available catalog types |
| --------- | ----------------- | --------- | ----------------------- |
| Dashboard | `dashboard`       | Portfolio | datasets and analyses   |
| Broker    | `broker`          | Broker    | datasets and analyses   |
| Asset     | `asset`           | Asset     | datasets and analyses   |
| FX        | `fx`              | FX        | datasets and analyses   |

Static catalog applicability filters where an item may be offered. Runtime applicability can additionally reject facts
such as an Asset analysis requiring a position or an FX analysis requiring direct exposure.

## 📋 Manifests

`dataset_manifest` records what was actually composed:

```yaml
dataset_manifest:
  - dataset_id: portfolio.overview
    dataset_version: 2
    role: required
  - dataset_id: portfolio.asset_comparison
    dataset_version: 2
    role: optional
```

Direct data exports use role `selected`. Analysis exports use `required` or `optional`; an omitted optional dataset
has no manifest row.

- **Sampling and events.** The API response also carries top-level `technical_sampling` and `event_selection`
  manifests when those policies were used. Component payloads carry detailed event selection summaries.
- **Where they print.** Clipboard rendering places the dataset, technical-sampling, and event-selection manifests in
  the metadata block; component payloads remain in Snapshot Data.
- **Technical manifest.** The public one contains one request-level `detail_level`, the price `bucket_count`, and
  per-indicator identity, `temporal_class`, and `bucket_count`. Sampling parameters `P`, `M`, and `K` are internal
  mathematical diagnostics, never copied into the prompt.
- **FX coverage.** FX responses may carry `meta.history_coverage` with requested and available periods, calendar-day
  coverage, observed/backfilled counts, and a partial-history reason code. The prompt renderer shows normalized
  coverage as a percentage.

## 📚 In this guide

- 🎯 **[Focused Technical Projections](technical_projections.md)** — projection components, coverage counts, price and
  rate gaps, broker universes.
- 🛡️ **[Drawdown and Risk Evidence](risk_evidence.md)** — drawdown context, risk evidence, recent volatility, and the
  task-specific evidence datasets.
- 📝 **[Exact Prompt Order](prompt_order.md)** — the sections of Export Data and Request Analysis, in order, and the
  trusted text around the data.
- 🗂️ **[Snapshot Data Tables](snapshot_tables.md)** — how each component prints in the prompt, and the Additional Data
  guidance.
- 🛑 **[Validation and Failures](validation.md)** — the density probe, typed validation errors, partial success, and
  the clipboard boundary.

## 🔗 Related Documentation

- [AI Export Overview](../ai_export_snapshot.md)
- [Technical Sampling](../ai_export_sampling.md)
- [Probe Workflow & Review](../ai_export_probe_workflow.md)
- [Signal Plugin Guide](../signal_plugin_guide/index.md)
