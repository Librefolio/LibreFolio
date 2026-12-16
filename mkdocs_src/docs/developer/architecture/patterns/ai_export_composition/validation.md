# 🛑 Validation and Failures

How AI Export proves its output and how it fails: the real prompt density probe, the typed errors that stop an invalid
catalog, the partial-success rules of a snapshot, and the frontend boundary that turns it into clipboard text.

## 🧪 Real Prompt Density Probe

The permanent probe exercises the same path as the UI:

```text
login
→ runtime catalog
→ official frontend request builder
→ POST /api/v1/ai-export/snapshot
→ official prompt renderer
→ saved prompt file
→ filesystem measurements
```

Run the standard audit, the public catalog, from the repository root:

```bash
LIBREFOLIO_AI_EXPORT_PROBE_PASSWORD='<local probe password>' \
pipenv run python backend/test_scripts/diagnostics/ai_export_real_prompt_probe.py \
  --manifest-shape slim \
  --normalize-copy-credentials
```

The password is read only from the process environment and is never written to the output. Credential normalization,
when explicitly requested, modifies only the disposable runtime copy.

For smoke, targeted, comparison, partial-history, and Task Adequacy workflows, see
[Probe Workflow & Review](../ai_export_probe_workflow.md) and the project `ai-export-probe-tuning` skill. Always inspect
the current `--help`; do not copy historical flags without verification.

### 🎛️ The Default Profile, `public-catalog-v1`

- **Scope.** One data-rich user, the full Dashboard scope, one deterministic Broker, one deterministic Asset, and one
  deterministic FX pair.
- **Selections.** The public catalog only: its datasets and analyses, so every measured prompt is one the UI can copy.
  The internal datasets are pieces of an analysis and are never measured on their own.
- **Periods.** 3M and 1Y across all detail levels.

### 🗄️ Data and Output

The probe creates an immutable source snapshot from the local production database, launches a lifespan-disabled API
on an independent copy, and verifies that the source snapshot's primary SQLite file remains unchanged. A concurrently
running production server may still change the original database independently; that drift is recorded separately.

Each timestamped run contains:

```text
real_prompt_probe/<run_id>/
├── prompts/
├── canonical/
├── metrics.json
├── summary.md
├── run_manifest.json
└── failures.json
```

`metrics.json` keeps canonical JSON measurements as diagnostics, but the primary decision metric is always the content
reread from the final rendered prompt file. Canonical payload files are not retained by default; use
`--keep-canonical` only when debugging a specific case.

## 🛑 Validation Errors

AI Export validates its structural definitions with explicit `if … raise` checks that raise typed exceptions, never
with `assert`.

- **Why not `assert`.** Python strips `assert` statements when it runs with optimizations (`python -O`), so an `assert`
  guard would vanish exactly where a corrupted catalog must still be stopped. The typed guards stay active in both
  modes.
- **When they run.** The default registries are built when `runtime_service.py` is imported, so an invalid definition
  stops the import of the API application before any request is served.

Paths below are relative to `backend/app/services/ai_export/`.

| Definition | Typed error (subclasses) | Source |
| ---------- | ------------------------ | ------ |
| Component declarations and registry: duplicate IDs, unknown or cyclic dependencies, declared catalog size | `ComponentSpecError`; `ComponentRegistryError` (`DuplicateComponentIdError`, `UnknownComponentError`, `ComponentDependencyCycleError`) | `components/spec.py`, `components/registry.py`, `components/catalog.py` |
| Domain component fragments: Portfolio/Broker and Asset/FX sizes, placeholder replacement, unique Asset/FX IDs | `PortfolioBrokerRegistryError`, `AssetFxRegistryError` (each with `DuplicateReplacementComponentIdError`, `MissingPlaceholderComponentError`, `PlaceholderMetadataMismatchError`) | `components/portfolio_broker_registry.py`, `components/asset_fx_registry.py` |
| Dataset declarations and registry: duplicates, unknown datasets or components, domain mismatches, public and total dataset counts | `DatasetSpecError`; `DatasetRegistryError` (`DuplicateDatasetIdError`, `UnknownDatasetError`, `UnknownDatasetComponentError`, `DatasetComponentDomainMismatchError`) | `datasets/spec.py`, `datasets/catalog.py` |
| Analysis declarations and registry: duplicates, unknown datasets, domain mismatches, suggestion visibility, public analysis count | `AnalysisSpecError`; `AnalysisRegistryError` (`DuplicateAnalysisIdError`, `UnknownAnalysisError`, `UnknownAnalysisDatasetError`, `AnalysisDatasetDomainMismatchError`, `AnalysisSuggestionVisibilityError`) | `analyses/spec.py`, `analyses/catalog.py` |
| Indicator temporal policy: one row per bucket detail level, each covering every Signal temporal class | `IndicatorPolicyError` | `temporal/policy.py` |
| Detail-level mapping: `DetailLevel` to `BucketDetailLevel`, total in both directions | `DetailLevelMappingError` | `dependencies.py` |

### 🧮 Per-Request Errors

Composition applies the same discipline per request. `Composer` (`composer.py`) raises three errors, all derived from
`ComposerError`:

| Error | When | API answer |
| --- | --- | --- |
| `UnsupportedDetailLevelError` | a detail level the dataset does not support | `422 selection_not_applicable`, `reason_code` `unsupported_detail_level` |
| `DatasetVersionMismatchError` | an explicit dataset version that differs from the registry | `409 version_mismatch` |
| `AnalysisVersionMismatchError` | an explicit analysis version that differs from the registry | `409 version_mismatch` |

- **Too many days of prices.** A required component whose prices exceed one request's budget
  (`BulkTooManyDaysError`) is the same 422 with `reason_code` `too_many_price_days`: a shorter period brings it back
  within reach, so the panel says so.
- **Scope mismatch.** A `BuildContext` whose bucket plan does not match its scope raises `BuildContextScopeError`
  (`dependencies.py`). So does a component built without a scope, or with the scope of another domain: every component
  checks it through `require_scope`.

The guards add no identity of their own: component, dataset, and analysis IDs, their versions, and the canonical
catalog ordering stay as declared. `./dev.py test services ai-export` runs `test_ai_export_structural_invariants.py`,
which breaks the catalog-size, unique Asset/FX ID, indicator-policy, and detail-level-mapping guards one at a time in a
fresh interpreter, with and without `-O`, and expects the typed error each time.

## 🚨 Failure and Partial-Success Semantics

| Situation                                         | Result                                                                                                             |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| Required component raises                         | Whole snapshot fails with `503 snapshot_source_failure`; too many days of prices: `422`, `too_many_price_days`.    |
| Optional component raises                         | Component omitted; diagnostic remains internal.                                                                    |
| Required dataset component raises                 | Analysis fails closed.                                                                                             |
| Optional dataset has a required-component failure | Entire optional dataset is skipped.                                                                                |
| Builder returns an empty valid payload            | Section remains successful and included.                                                                           |
| An eligible asset has no price series             | Section stays successful; the asset is listed in `uncovered_assets` with its `reason_code` (a single Asset: a `reason_code`, with a `null` `currency` except for `no_price_in_period`), never a `503`. |
| Analysis facts fail applicability                 | `422 selection_not_applicable`.                                                                                    |
| Signal result is `unavailable` or `failed`        | Only that indicator instance is omitted.                                                                           |
| Signal result is `ok` or `partial`                | Indicator is exported with its available canonical series.                                                         |
| FX warm-up dates precede source history           | Missing prefix dates are skipped; available observations and calculable Signal are returned with coverage warning. |
| No FX rate exists on or before snapshot date      | Snapshot fails with a typed source reason.                                                                         |
| Contract identity differs                         | `409 version_mismatch`; no fallback.                                                                               |

An eligible asset has no price series when it has no stored price up to the period end, stored prices in mixed
currencies, or prices stored only before the period
([Assets Without a Price Series](technical_projections.md#assets-without-a-price-series)).

Signal omission is intentionally narrower than component failure: one non-calculable indicator does not remove sibling
indicators, the technical component, or unrelated datasets.

## 📎 Frontend Clipboard Boundary

Frontend flow:

1. load and validate catalog compatibility;
2. submit selected V1 IDs and versions;
3. validate snapshot identity and analysis contract;
4. render safe deterministic text;
5. write through the shared writer (`writeTextToClipboard`, `lib/utils/clipboard.ts`): the Clipboard API, then the
   textarea copy when the API is missing or refuses.

Clipboard transport changes only how the same final prompt is copied. It never switches builders, serializers,
financial logic, sampling, or contract versions. No network request to an AI provider occurs.

The options panel decides what is requested and when the copy happens (`AiExportMenu.svelte`,
`AiExportOptionsPanel.svelte`, `aiExportOptions.ts`, `aiExportMemory.ts`).

### 🧭 Request Context and Defaults

- **Period.** Each page sends the end of its own date range as `snapshotAsOf`, and `resolveAiExportPeriod` counts the
  AI period back from it: `3m`/`6m`/`1y` subtract calendar months, clamped to the month end; Custom takes a positive
  number of days, weeks, months, or years.
- **Dashboard brokers.** The Dashboard always sends its explicit owned-Broker set (`getOwnedBrokers`: `OWNER` role with
  a share above 0 or unset, narrowed by the Broker filter), so the backend never widens a Portfolio request.
- **Broker page.** It sends its `broker_id`.
- **Asset and FX pages.** They send no `broker_ids`, so the backend scopes them to the Brokers the user owns, by the
  same rule, each at the user's share. A user who owns none gets the market-only selections, and a `422`
  `no_owned_brokers` for the others.
- **Choices off before the click.** Each catalog entry carries `reads_brokers`, the backend's own rule
  (`selection_reads_brokers`). At each opening the menu reads whether the user owns a Broker, by `getOwnedBrokers`.
  For a user who owns none, a choice with `reads_brokers` stays in the list, off, with `aiExport.noOwnedBrokers` under
  it; a starting choice that is off gives way to the first one on (`aiExportAvailability.ts`,
  `reconcileAiExportOptions`). When every choice reads Brokers, as on the Dashboard, the same sentence stands under the
  selection and the prepare button is off. While the fact is unknown nothing is off, and the `422` stays the safety
  net.
- **Defaults.** Dashboard `portfolio.pac_planning`, Broker `broker.review`, Asset `asset.market_analysis`, FX
  `fx.pair_analysis`; detail `standard` when the selection supports it (`resolveDefaultDetailLevel`); period `3m`.
- **Response language** follows the interface locale (`aiExportResponseLanguageFromLocale`: English, Italian, French,
  or Spanish); the panel has no language control.
- **Applicability** is not pre-checked, owned Brokers aside: the panel lists every compatible selection of the domain,
  and a runtime `422 selection_not_applicable` surfaces as an error toast.

### 📏 Size Gate

The estimate is `ceil(UTF-16 code units / 4)`:

| Estimate | Severity | The panel |
| --- | --- | --- |
| up to 20,000 | `normal` | copies at once |
| above 20,000 (`AI_EXPORT_TOKEN_WARNING_THRESHOLD`) | `warning` | shows the final size with **Use Compact** (hidden on Compact) and **Copy Anyway** |
| from 60,000 (`AI_EXPORT_TOKEN_LARGE_THRESHOLD`) | `large` | the same |

Copy Anyway stores the options fingerprint, so the same options copy without asking while the draft lives.

### 📋 Refused Copy, Progress and Draft Memory

- **A refused copy.** The browser may refuse to write, most often because the window is not the active one when the
  answer arrives. The prepared text and its context stay, and the panel offers **Copy the ready text**
  (`ai-export-copy-ready`), whatever the size: it copies that text, with no new request.
- **Refusal reasons.** The error (`AiExportClipboardUnavailableError`) carries a `reason`: `not_focused` (the document
  had no focus) gets its own message, `refused` keeps the permission one. A change of the options drops the ready text.
- **Progress.** While it prepares, the panel shows the client's real steps as text, with a bar that only moves
  (`prefers-reduced-motion`: it stands): `request` (the server computes the snapshot), `render` (the prompt is
  written), `copy`.
- **Who reports a step.** `prepareAiExport` reports the first two through `onstep`; the copy is the menu's. The server
  reports no finer step, so none is invented and no percentage is shown.
- **Draft memory.** Options, the notes draft, and that fingerprint are kept per memory key (`portfolio`,
  `broker:<id>`, `asset:<id>`, `fx:<slug>`) in an in-memory cache mirrored to `sessionStorage`
  (`lf_<userId>_ai_export_session_<key>`) for 10 minutes (`AI_EXPORT_MEMORY_TTL_MS`).
- **Clearing.** A client-session transition (logout or a new login) clears them together with any `localStorage` draft
  of the older format. An expired draft, or one the current catalog or domain does not accept, falls back to the
  defaults.
