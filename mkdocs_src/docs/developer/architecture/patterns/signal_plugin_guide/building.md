# 💻 Building a Signal Plugin

How to write a signal plugin: a complete example, its folder and translations, the parameter metadata the generic
form reads, its AI Export temporal rules, and the checklist. The members it declares are in the
[Plugin Contract](contract.md#plugin-contract).

---

## 💻 Complete Example

The example below adds an Asset-only Typical Price line:

$$
TP_t = \frac{H_t + L_t + C_t}{3}
$$

```python
# backend/app/services/signal_plugins/typical_price/plugin.py
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.signals import (
    SignalAggregationProfile,
    SignalAxisRole,
    SignalAxisSpec,
    SignalCategory,
    SignalComputation,
    SignalDomain,
    SignalEventPoint,
    SignalExecutionContext,
    SignalInputRequirements,
    SignalLineSeries,
    SignalOutputSpec,
    SignalPriceField,
    SignalPricePoint,
    SignalSeriesKind,
    SignalUnit,
    SignalValuePoint,
    SignalViewTransform,
    SignalWarmupRequirement,
)
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.signals.base import SignalPlugin
from backend.app.services.signals.registry import SignalPluginRegistry


class TypicalPriceParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


@register_plugin(SignalPluginRegistry)
class TypicalPriceSignalPlugin(SignalPlugin):
    signal_code = "TYPICAL_PRICE"
    implementation_version = "1.0.0"
    category = SignalCategory.TREND
    display_name_key = "signals.typicalPrice.name"
    description_key = "signals.typicalPrice.description"
    semantic_id = "typical_price"
    semantic_description = "Averages the high, low, and close of each session."
    icon = "⚖️"
    docs_path = (
        "financial-theory/technical-analysis/indicators/typical-price/"
    )
    params_model = TypicalPriceParams
    input_requirements = SignalInputRequirements(
        price_fields=[
            SignalPriceField.HIGH,
            SignalPriceField.LOW,
            SignalPriceField.CLOSE,
        ]
    )
    output_specs = (
        SignalOutputSpec(
            key="typical_price",
            label_key="signals.typicalPrice.output",
            semantic_id="typical_price.value",
            semantic_description="Mean of the high, low, and close prices.",
            kind=SignalSeriesKind.LINE,
            aggregation_profile=SignalAggregationProfile.LAST_WITH_RANGE,
            unit=SignalUnit.PRICE,
            axis=SignalAxisSpec(
                key="price",
                role=SignalAxisRole.PRICE,
            ),
            view_transform=SignalViewTransform.BASE_PERCENTAGE,
        ),
    )
    compatible_domains = (SignalDomain.ASSET,)
    annotation_capabilities = ("line_crossover",)
    # computes_on_quote_days is inherited (True): compute() receives sessions only.

    @classmethod
    def warmup_requirement(
        cls,
        params: TypicalPriceParams,
        context: SignalExecutionContext,
    ) -> SignalWarmupRequirement:
        return SignalWarmupRequirement(
            minimum_points=1,
            stabilization_points=0,
            total_points=1,
        )

    def compute(
        self,
        price_points: Sequence[SignalPricePoint],
        event_points: Sequence[SignalEventPoint],
        params: TypicalPriceParams,
        context: SignalExecutionContext,
    ) -> SignalComputation:
        spec = self.output_specs[0]
        points = []
        for point in price_points:
            if point.high is None or point.low is None or point.close is None:
                raise ValueError("Typical Price requires high, low and close")
            points.append(
                SignalValuePoint(
                    date=point.date,
                    value=(
                        float(point.high)
                        + float(point.low)
                        + float(point.close)
                    )
                    / 3,
                )
            )

        return SignalComputation(
            series=[
                SignalLineSeries(
                    key=spec.key,
                    label_key=spec.label_key,
                    semantic_id=spec.semantic_id,
                    semantic_description=spec.semantic_description,
                    unit=spec.unit,
                    axis=spec.axis.model_copy(deep=True),
                    view_transform=spec.view_transform,
                    points=points,
                )
            ]
        )
```

---

## 🗂️ Folder and Translations {: #folder-and-translations }

No central registration list is required. The plugin is a folder of `signal_plugins/`, and
discovery loads its `plugin.py` as `backend.app.services.signal_plugins.typical_price.plugin`,
which triggers `@register_plugin(SignalPluginRegistry)`:

```text
backend/app/services/signal_plugins/
├── __init__.py        ← its docstring; the contract is `signals/base.py`
└── typical_price/
    ├── __init__.py    ← its docstring and nothing else
    ├── plugin.py      ← the code above
    └── i18n/          ← en.json, it.json, fr.json, es.json
```

Import and patch the plugin's names from `backend.app.services.signal_plugins.typical_price.plugin`:
the package re-exports nothing. A helper only this plugin uses sits beside `plugin.py` as `_*.py`.
[Plugin Folder Layout](../registry_pattern.md#plugin-layout) has the discovery rules and the gate that
keeps them, `./dev.py test utils gate-plugin-layout`.

### 🌐 The plugin's translation space

The plugin's translation space is the parent of its `display_name_key`, here
`signals.typicalPrice`, and its fragment holds every key under it — the name, the description,
the output labels, and any reference level or region:

```json
{"signals": {"typicalPrice": {"name": "Typical Price", "description": "Average of high, low and close", "output": "Typical price"}}}
```

The space need not match the folder's name: the `drawdown` plugin's is `signals.riskDrawdown`.
Add the keys in the four languages and name the folder with `--into`: without it, the first key of
a new plugin lands in the `charts` subsystem, which owns the `signals` prefix.

```bash
./dev.py i18n add "signals.typicalPrice.name" --en "Typical Price" --it "…" --fr "…" --es "…" --into signal_plugins/typical_price
./dev.py i18n add "signals.typicalPrice.description" --en "Average of high, low and close" --it "…" --fr "…" --es "…" --into signal_plugins/typical_price
./dev.py i18n add "signals.typicalPrice.output" --en "Typical price" --it "…" --fr "…" --es "…" --into signal_plugins/typical_price
./dev.py i18n where "signals.typicalPrice.output"   # backend/app/services/signal_plugins/typical_price/i18n/en.json (exists)
```

### 🧩 Keys outside the plugin's space

Keys outside the plugin's space stay in the `charts` subsystem, where `add` puts them by itself:

| Keys | Examples |
|---|---|
| Parameter captions and tooltips named by `x-i18n-key` and `x-tooltip-key` | `chartSettings.params.*`, `chartSettings.tooltips.*` |
| Units | `signals.units.*` |
| A reference level several plugins share | `signals.reference.zero` |
| The window tooltip of Rolling Volatility, Sharpe, Semi-deviation, Omega and Beta | `signals.tooltips.riskWindow` |
| The target return of Semi-deviation and Omega | `chartSettings.params.targetAnnualReturn`, `signals.tooltips.targetAnnualReturn` |

A tooltip inside the plugin's space belongs to its fragment like any other key: `calendar_rolling_return` keeps
`signals.riskRollingReturn.windowTooltip` there.

`./dev.py test utils gate-plugin-i18n-ownership` keeps every key the plugin declares in its space in its fragment
([A Plugin's Translations](../registry_pattern.md#plugin-translations)): `display_name_key`, `description_key`,
and the `label_key` and `description_key` of its outputs, reference levels and regions.

---

## 🎛️ Parameter Metadata {: #parameter-metadata }

Parameters are ordinary Pydantic fields. JSON Schema extensions control the generic
frontend form. The SMA period (`signal_plugins/sma/plugin.py`):

```python
period: int = Field(
    20,
    ge=2,
    le=500,
    json_schema_extra={
        "x-i18n-key": "chartSettings.params.period",
        "x-control-order": 1,
        "x-suffix": "sessions",
        "x-step": 1,
        "x-tooltip-key": "chartSettings.tooltips.sessionPeriod",
    },
)
```

### 📏 Units: `x-suffix`

`x-suffix` names the unit shown next to the input. It matches what the periods count
([Sessions or Calendar Days](contract.md#sessions-or-calendar-days)), with a shared tooltip:

| Unit | Declaration | Tooltip | Used by |
|---|---|---|---|
| sessions | `"x-suffix": "sessions"` | the shared `chartSettings.tooltips.sessionPeriod`, unless the period needs its own explanation (EMA, MACD/PPO, and Stochastic RSI keep dedicated tooltip keys) | session periods |
| return observations, one per quote day with a return | `"x-suffix": "observations"` | the shared `signals.tooltips.riskWindow` | the `window` of Rolling Volatility, Sharpe, Semi-deviation, Omega and Beta |
| calendar days | `"x-suffix": "days"` | its own `signals.riskRollingReturn.windowTooltip` | the `window_days` of `calendar_rolling_return` |

`SignalParamControl.svelte` renders the suffix through the i18n key `signals.units.<suffix>` and falls back to the
raw value when the key is missing:

- a symbol such as `%` or `σ` needs no key;
- a word unit needs `signals.units.<suffix>` in the four languages. The units are shared by every plugin, so they
  live in the `charts` subsystem, where `./dev.py i18n add` writes them without `--into`.

### 🧭 Semantic controls: `x-control`

`x-control` replaces a parameter's field with a semantic control, never by signal code
(`schemaMapper.ts` refuses any other value; `test_signal_plugin_matrix.py` pins who declares one):

| Value | Control | Declared by |
|---|---|---|
| `"comparison_asset"` | The asset picker (`SignalAssetParamControl.svelte`, the shared asset panel). The chart's own asset is listed as not selectable, with its reason: an asset compared with itself says nothing. | Rolling Beta's `comparison_asset_id` |
| `"risk_free_rate"` | The reader's one risk-free rate, shared with the risk pages. The chart shows no field, only the rate it uses, and `requestBuilder.ts` sends the shared value as an annual fraction, whatever the configuration saved. | Rolling Sharpe's `risk_free_annual_rate`; the `target_annual_return` of Rolling Semi-deviation and Rolling Omega |

Prefer schema metadata over frontend conditionals. New parameter shapes should be added
to the shared JSON Schema mapper only when they are reusable across plugins.

### 🔗 Composite indicators: `x-affects-outputs`

For composite indicators, `x-affects-outputs` lists the output keys changed by a
parameter. The generic card resolves those keys to localized component labels.

!!! example "Stochastic RSI"

    The main period affects `%K` and the derived `%D` (`"x-affects-outputs": ["k", "d"]`), `dPeriod` affects `%D`
    only, and the threshold parameters affect the `%K` zones.

---

## ⏱️ AI Export Temporal Contract {: #ai-export-temporal-contract }

An indicator included in AI Export declares semantic speed through
`ai_export_temporal_rules`. Plugin owns classification; central AI Export policy owns
Compact/Standard/Full parameters, formula, and bucket construction.

Use one fixed rule when all supported parameter sets represent one time horizon:

```python
ai_export_temporal_rules = (
    SignalAiExportTemporalRule(
        temporal_class=SignalTemporalClass.MEDIUM_FAST,
    ),
)
```

Use exact parameter rules when one plugin represents materially different horizons.
EMA (periods 20, 50 and 200) and SMA (periods 50 and 200) do this. EMA's rules:

```python
ai_export_temporal_rules = (
    SignalAiExportTemporalRule(
        temporal_class=SignalTemporalClass.MEDIUM,
        parameter_match={"period": 20},
    ),
    SignalAiExportTemporalRule(
        temporal_class=SignalTemporalClass.SLOW,
        parameter_match={"period": 50},
    ),
    SignalAiExportTemporalRule(
        temporal_class=SignalTemporalClass.VERY_SLOW,
        parameter_match={"period": 200},
    ),
)
```

`resolve_ai_export_temporal_class()` validates parameters, compares normalized JSON
values exactly, and requires exactly one matching rule. Unknown or ambiguous matches
raise; no official plugin uses a default or signal-code fallback.

Temporal class changes exported numeric history density only. It does not change
calculation input, warm-up, output validation, latest values, period summaries, states,
or annotation detection. Multi-output indicators use one shared grid for every output.
See [AI Export Technical Sampling](../ai_export_sampling.md) for formula, matrix, mappings,
event selection, and tests.

---

## ✅ Adding a Plugin

1. Create a folder `signal_plugins/<name>/` holding the code in `plugin.py` and an
   `__init__.py` with the plugin's docstring and nothing else
   ([Folder and Translations](#folder-and-translations)).
2. Define a strict Pydantic parameter model.
3. Declare required price fields/events and compatible domains.
4. Decide what the periods count ([Sessions or Calendar Days](contract.md#sessions-or-calendar-days)): sessions
   (keep the inherited `computes_on_quote_days = True`), the return observations of the prepared series
   (`uses_prepared_asset_series`, `computes_on_quote_days = False`), or a calendar span
   (`computes_on_quote_days = False`). Declare the matching `x-suffix`.
5. Declare every canonical output in `output_specs`.
6. If AI Export will curate the plugin, declare fixed or parameter-matched
   `ai_export_temporal_rules`; never add a signal-code branch to AI Export.
7. Implement parameter-aware `warmup_requirement()` in the units the plugin receives
   (sessions for a quote-day plugin); the plan converts them to calendar days.
8. Implement and normalize `compute()`.
9. Validate semantic input/output and provide AI descriptions and annotations.
10. Add the plugin's UI keys in the four languages to its fragment,
    `signal_plugins/<name>/i18n/`, with
    `./dev.py i18n add <key> --en … --it … --fr … --es … --into signal_plugins/<name>`.
11. Add the English financial-theory page referenced by `docs_path`.
12. Add focused numerical/parity tests, temporal-rule resolution tests, and shared-grid
    tests for multi-output indicators.
13. Update the registry pins in `test_signal_plugin_matrix.py` (code sets,
    `EXPECTED_IMPLEMENTATION_VERSIONS`, `EXPECTED_PARAM_UNITS`), curated AI Export
    bundle expectations when applicable, and the initial class mapping documentation.
14. Verify the selected detail/class matrix row and sampling/event manifests.
15. Run the catalog, plugin, service, API, frontend, and documentation gates.

Useful commands, from the repository root:

```bash
./dev.py test services signal-plugin-matrix
./dev.py test services signal-service
./dev.py test api signal-catalogs
./dev.py test utils gate-plugin-layout
./dev.py test utils gate-plugin-i18n-ownership
./dev.py i18n check
./dev.py api sync
./dev.py front check
./dev.py mkdocs build
./dev.py mkdocs check-links
```
