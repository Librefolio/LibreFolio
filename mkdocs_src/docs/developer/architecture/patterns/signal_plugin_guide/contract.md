# 📋 Signal Plugin Contract

What a signal plugin declares, what its periods count, how it styles its outputs, and which statuses the service
lets its results take. The overview is in the [Signal Plugin Guide](index.md).

---

## 📋 Plugin Contract {: #plugin-contract }

Every concrete plugin must declare:

| Member | Purpose |
|---|---|
| `signal_code` | Stable uppercase identifier used by APIs and saved settings. |
| `implementation_version` | Version of the plugin's numerical behavior. |
| `category` | Trend, momentum, volatility, volume, or risk. |
| `display_name_key` | Frontend i18n key for the human-readable name. Its parent (`signals.rsi` for `signals.rsi.name`) is the plugin's translation space, held by its `i18n/` fragment (see [Folder and Translations](building.md#folder-and-translations)). |
| `description_key` | Frontend i18n key for the short selector description. |
| `semantic_id` / `semantic_description` | Canonical identity and neutral, non-prescriptive meaning exposed to AI consumers (`describe_for_ai()`). |
| `icon` | Emoji displayed by the signal selector. |
| `docs_path` | MkDocs path opened by the UI information button. |
| `params_model` | Pydantic model with `extra="forbid"` and JSON Schema UI metadata ([Parameter Metadata](building.md#parameter-metadata)). |
| `input_requirements` | Required OHLCV fields, events, coverage, and data policy. |
| `computes_on_quote_days` | Inherited `True`: the plugin computes on sessions. Set `False` only for calendar spans or the prepared series ([Sessions or Calendar Days](#sessions-or-calendar-days)). |
| `output_specs` | Declared line/area/bar/band components with semantic ids, an explicit `aggregation_profile`, descriptions, styles, units, axes, levels, and regions. |
| `compatible_domains` | `ASSET`, `FX`, or both. |
| `annotation_capabilities` | Supported generic annotation primitives. |
| `ai_export_temporal_rules` | Plugin-owned fixed or parameter-matched AI Export temporal classes ([AI Export Temporal Contract](building.md#ai-export-temporal-contract)). |
| `warmup_requirement()` | Parameter-aware minimum and stabilization history. |
| `compute()` | Numerical implementation returning `SignalComputation`. |

The base class converts this declaration into `SignalCatalogDefinition`. Therefore the
frontend receives names, descriptions, parameter controls, required data, output shapes,
and documentation links without a signal-specific UI implementation.

The catalog the API sends leaves out what only the backend reads. The definition keeps these fields, but they are not
sent:

- `annotation_capabilities`;
- the AI Export description, events and temporal rules: the AI Export asks the plugin class (`describe_for_ai()`,
  `resolve_ai_export_temporal_class()`);
- the service's input rules: events, coverage, data policy, prepared series, comparison asset, meaningful volume. Of
  `input_requirements` only `price_fields` and `event_types` are sent;
- each output's `supports_value_regions`.

### 👁️ Catalog visibility

`catalog_visible` (inherited `True`) decides whether the plugin appears in that catalog.
`SignalPluginRegistry.list_definitions()` skips a plugin that sets it to `False`, so no
selector offers it, while a request naming its code still runs. None of the 24 registered
plugins sets it.

`calendar_rolling_return` (`ASSET_CALENDAR_ROLLING_RETURN`) is in the catalog like the others, as the **Rolling
Return** of the Risk group. The asset chart also requests it by its code for its **Rolling Return** mode (see
[Chart internals](../../../frontend/components/charts/detail-charts.md#asset-detail-prices-and-rolling-return)).

| Catalog | Endpoint | Plugins |
|---|---|---|
| Asset | `GET /api/v1/assets/prices/signals` | the 24 whose `compatible_domains` include `ASSET`: all of them |
| FX | `GET /api/v1/fx/currencies/signals` | the 10 that also declare `FX`: the 9 close-only EMA, SMA, KAMA, MACD, PPO, ROC, RSI, Stochastic RSI and Bollinger Bands, and the calendar Rolling Return |

`test_signal_plugin_matrix.py` pins both sets.

### 🪣 Aggregation profiles

`aggregation_profile` says which point stands for a bucket when an output is reduced to one point
per bucket, by a chart drawing weekly or monthly points or by an AI Export technical component.

| Profile | Point kept |
|---|---|
| `first_with_range` | the earliest |
| `last_with_range` | the latest |
| `min_with_range` | the smallest (the earliest among equal values) |
| `max_with_range` | the largest (the earliest among equal values) |
| `band_envelope` | a band's lowest `lower`, its last `middle` and its highest `upper` |

The rule has one home per stack, tied by shared tests:

- **Backend**: `backend/app/services/signals/aggregation.py` (`select_point()`, `scalar_representative()`,
  `band_envelope()`). AI Export's temporal aggregators (`ai_export/temporal/aggregators.py`) go through it.
- **Browser**: `selectSignalRepresentative()` and `bandRepresentative()` in
  `frontend/src/lib/components/charts/timeSeriesAggregation.ts`.
- **Tie**: the shared fixture `backend/test_scripts/fixtures/signals/aggregation_profiles.v1.json`, which the tests
  of both stacks read, and `test_signal_aggregation.py` (`./dev.py test services signal-aggregation`).

### 📉 Sampled series

The same module also holds `sample_signal_series()`, which reduces a whole series, not one
bucket. It serves an item of `POST /assets/prices/query` that asks a weekly or monthly sample with
`signals` (see [Sampled Price Series](../../../backend/assets/architecture/sampling.md#price-query-sampling)).

- Each series of the item's signals comes back with one point per bucket, as the compact chart
  (`downsampleRenderedSignal()`, in the same `timeSeriesAggregation.ts`) draws it. A line or an area keeps its gaps.
- With the backend's reduction a point keeps only its bucket's date and, for a calendar return, its `provenance`.
  The browser, reducing the daily series itself, also adds the real day and the number of days of the bucket.
- The series of one signal are then aligned (`align_signal_series()`): they leave on the same dates, a point without
  a value where a series has none (a warm-up that ends inside the range), as `SignalResult` wants them.
- A client reads the step from the answer's `resolution`, never from the density of a signal's series. A series is
  daily inside a weekly or monthly answer when no output spec describes it or when its reduction keeps no point.
- A second shared table, `backend/test_scripts/fixtures/signals/signal_sampling_cases.v1.json`, ties it: pytest
  reads every case, Vitest the cases the browser draws the same way.

A plugin needs nothing new for it. The reduction reads each output's `aggregation_profile` from `output_specs`
(matched to the series by `key`) and the series' kind. A new output only declares a profile that fits its kind:
`band_envelope` for a band, one of the four scalar profiles for a line, an area or a bar. `SignalOutputSpec`
refuses a band/scalar mismatch when it is built, and `sample_signal_series()` raises `ValueError` on one.

---

## 📅 Sessions or Calendar Days {: #sessions-or-calendar-days }

`computes_on_quote_days` decides what a plugin's periods count. When it is `True` (the
inherited default), `SignalService` hands the plugin only the **quote days** of its
input, the sessions, so a period of N means N sessions, as the standard definitions
count them: SMA 200 is 200 sessions, not 200 calendar days.

A plugin's periods count one of three things, and its parameters declare which:

| Periods count | `computes_on_quote_days` | Input | `x-suffix` | Example |
|---|---|---|---|---|
| sessions | `True` (inherited) | the quote days only | `"sessions"` | SMA's `period` |
| return observations | `False` | the prepared series (`input_requirements.uses_prepared_asset_series`) | `"observations"` | the `window` of Rolling Volatility |
| calendar days | `False` | every calendar point | `"days"` | `calendar_rolling_return`'s `window_days` |

Set `computes_on_quote_days = False` only in the last two cases:

- the windows are calendar spans by definition, as in `calendar_rolling_return`: its
  input keeps every calendar point, and its window is declared in days;
- the plugin uses the prepared series, as the six prepared-series risk signals do (drawdown, rolling beta, Sharpe,
  volatility, Omega and semi-deviation): that series is already on the quote calendar, and the service never
  filters it.

### 📆 What a quote day is

A quote day is a point whose **price** was quoted on its own date: `backward_fill_info`
is `None` or `days_back == 0` (`is_quote_day()` in `signals/series.py`). The
exchange rate does not decide it: a quote converted with a rate carried from an earlier
day is still a session of the instrument.

On the Asset path, a stored weekend or market-holiday row that exactly repeats the previous close is marked as
carried before the signals run (`mark_market_closed_carries`, with the holiday table from
`market_calendar.ensure_market_holidays()`), so a stored carry is not a session either.

AI Export technical components follow the same rule; see
[Calculation Range, Exported Range, and Warm-up](../ai_export_sampling.md#calculation-range-exported-range-and-warm-up).

---

## 🎨 Plugin-owned presentation

Every output component can declare a canonical `style`:

```python
SignalOutputSpec(
    key="plus_di",
    label_key="signals.adx.plusDi",
    description_key="signals.adx.plusDiDescription",
    kind=SignalSeriesKind.LINE,
    unit=SignalUnit.INDEX,
    axis=adx_axis,
    style=SignalOutputStyle(
        color_role=SignalColorRole.POSITIVE,
        line_pattern=SignalLinePattern.SOLID,
    ),
)
```

Supported color roles are semantic (`primary`, `secondary`, `positive`, `negative`,
`neutral`, `accent`), not hard-coded hex colors. The frontend combines those roles with
the user-selected base color and uses the same metadata for both chart rendering and the
component legend inside the configuration card.

### 🖌️ Style editors in the card

- The card exposes one independent style editor per output component and per value region.
- Overrides are stored in `SignalConfig.componentStyles` and `SignalConfig.partitionStyles`. They affect every
  chart surface without changing signal parameters or triggering a backend recomputation.
- The legacy top-level `style` remains a backward-compatible default for old saved configurations and
  frontend-local signals.
- When value regions cover an output's complete numeric domain, the redundant parent
  component editor is hidden automatically: RSI, CCI, and MFI show only their editable zones.
- For mixed outputs, only the partitioned component is hidden; Stochastic RSI therefore keeps
  the `%D` component editor while `%K` is represented by its complete zone set.

| Output | The user customizes |
|---|---|
| Line | color, pattern, width, and endpoint markers |
| Band | its middle line and fill color |
| Histogram | signed green/red bars until the user chooses a component color, then that single color |

Value regions can declare their own `line_style`. The frontend applies those threshold
rules to returned points and derives contiguous visual slices at render time. For example,
RSI renders its neutral range as dashed while overbought and oversold segments remain
solid, without an RSI-specific frontend switch.

### 📐 Multi-output indicators

Multi-output indicators follow their financial definition:

- ADX uses three lines: ADX for strength, `+DI` for positive direction, and `-DI` for
  negative direction;
- MACD and PPO use two lines plus a histogram because the histogram is itself a defined
  output: line minus signal;
- Stochastic RSI uses `%K` plus the smoothed `%D` signal line.

---

## 🧱 Status and Data Policy {: #status-and-data-policy }

Each result has an explicit status:

| Status | Meaning |
|---|---|
| `ok` | Complete required input, complete warm-up, and valid visible output. |
| `partial` | Usable output with an explicit warning, such as incomplete stabilization. |
| `unavailable` | Required fields/history are insufficient, so calculation cannot start safely. |
| `failed` | Parameters, computation, output, or contract validation failed. |

The default policy is `STRICT_CONTIGUOUS`: missing required fields or date gaps are never
silently compacted. If a plugin can safely operate on one complete segment, it may declare
`ALLOW_PARTIAL_CONTIGUOUS`. The service prefers the newest segment that satisfies the
plugin's minimum history; otherwise it uses the longest sufficient segment. Output remains
partial and never jumps across the gap.

!!! warning "A long history is not automatically complete"

    An asset can contain decades of closing prices while still lacking `high`, `low`, or
    `volume` on one required date. OHLC/volume plugins will report the exact coverage
    problem instead of computing over silently altered input.

### 🚥 What the chart card shows

Coverage metadata includes both the total missing-point ratio and
`max_consecutive_missing_points`. The UI keeps the backend `partial` status visible, and the
chart card turns each result into one icon: `getSignalProblemSeverity()`
(`lib/features/signals/signalProblem.ts`) grades a problem, and `getSignalIssue()`
(`ChartSignalsSection.svelte`) adds the card's own checks.

| Icon | When |
|---|---|
| Spinner | A request is in flight; no problem from the previous answer is shown meanwhile |
| Red ⚠ (error) | `unavailable`, `failed`, or no result for the instance; no point loaded; an Asset comparison whose currency conversion failed |
| Amber ⚠ (warning) | An incomplete warm-up missing at least 5% of the requested points, or of unknown size |
| Amber ⚠ (warning) | Partial coverage or a data gap with coverage at most 95%, a missing streak longer than seven cadence points, or either unknown |
| Amber ⚠ (warning) | Any other `partial` problem; data that starts after the range start |
| Grey ℹ (notice) | An incomplete warm-up or a coverage gap below those thresholds |

An error or a warning also tints the card red or amber; a notice leaves it plain.

!!! example "Two coverage gaps"

    A signal over 100 requested points misses 3 of them in one streak: coverage is 97%, the streak is 3 points, so
    the card shows a grey notice. With 10 points missing, coverage falls to 90% and the card turns amber.

---

## 🚦 Enforced Status Matrix

A plugin never sets the status itself. `compute()` returns a `SignalComputation`, or raises
`SignalUnavailableError` (`backend/app/services/signals/base.py`) with an
*unavailable* `reason_code`, such as `undefined_metric` or `insufficient_history`, when the
result is mathematically undefined.

The service then assigns the status of a computed result and builds a `SignalResult`:

- `partial` when the warm-up is incomplete, partial coverage was used, or the availability
  reason is `partial_undefined_metric`;
- `ok` otherwise.

Its `validate_status_matrix` validator (`backend/app/schemas/signals/`) rejects every
combination outside this matrix:

| Status | Required | Forbidden |
|---|---|---|
| `ok` | `availability` and `warmup`; non-empty `series`; `can_compute=true` with a complete warm-up; no `reason_code` and no partial coverage; no missing value in any visible point | `error` |
| `partial` | `availability` and `warmup`; non-empty `series`; `can_compute=true`; at least one warning; an incomplete warm-up, partial coverage, or the `partial_undefined_metric` reason | `error` |
| `unavailable` | `availability` and `warmup`, with `can_compute=false`: the reason travels in `availability.reason_code` | `series`, `annotations`, `error` |
| `failed` | a structured `error` | `series`, `annotations` |

A `failed` result is further constrained by its error code:

| Failure | Error codes | `availability` and `warmup` |
|---|---|---|
| pre-compute | `unknown_signal`, `invalid_params`, `planning_error` | absent |
| runtime | `compute_error`, `invalid_output`, `contract_violation` | present, with `can_compute=true` |

Three rules apply whatever the status:

- when `availability` and `warmup` are both present, `availability.required_points` must
  equal the warm-up total (`warmup.requirement.total_points`), and
  `availability.warmup_complete` must equal `warmup.complete`;
- `risk_metadata` and `data_quality` are either both present or both absent;
- all series share identical dates and cardinality, with unique `key` and `semantic_id`
  values.

The service checks these rules on the result in the process. Some of the fields they read stay there and are not sent
by the API: the availability flags (`domain_compatible`, `can_compute`, `warmup_complete`, `partial_coverage_used`),
the coverage counts the service uses (contiguous, observed and backfilled points, internal gaps, event counts, last
date), the warm-up's stabilization, tolerance, full-history and loaded points, and `risk_metadata`. The reader learns
why a signal is not drawn from `availability.reason_code`.

### 🔌 What this means for a plugin

- Individual empty visible points (`None`) are accepted when the result is `partial`
  (incomplete warm-up or partial coverage) or when the plugin flags the window with an
  `undefined_metric_window` warning, which makes it `partial`. In a result that would
  otherwise be `ok`, they fail the instance with `invalid_output`.
- A visible series with no value at all yields `unavailable` when the warm-up is
  incomplete or the window is flagged as `undefined_metric_window`; otherwise the instance
  fails with `invalid_output`.
- Raise `SignalUnavailableError` with an unavailable reason only. A partial reason such as
  `incomplete_warmup` does not form a valid unavailable state, and the instance fails with
  `planning_error`.
- A result the matrix rejects never reaches the client as `ok` or `partial`: the service
  replaces it with a runtime `failed` result (`invalid_output`) for that instance only.
