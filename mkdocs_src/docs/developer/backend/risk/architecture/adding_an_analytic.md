# ➕ Adding a Risk Analytic {: #adding-an-analytic }

A new analytic is one folder that honours [The Plugin Contract](plugin_contract.md#plugin-contract).
The skeleton reads the scope's primary series; the steps say what each part must do.

```python
# backend/app/services/risk_plugins/my_analytic/plugin.py
from pydantic import BaseModel, ConfigDict

from backend.app.schemas.risk import RiskMode, RiskOutputKind, RiskScopeKind
from backend.app.services.platform.data_quality_thresholds import RISK_MIN_OBSERVATIONS
from backend.app.services.platform.provider_registry import register_plugin
from backend.app.services.risk.analytic_helpers import require_primary_returns
from backend.app.services.risk.base import RiskAnalytic, RiskComputation, RiskExecutionContext, RiskSeriesInputs
from backend.app.services.risk.registry import RiskAnalyticRegistry


class MyAnalyticParams(BaseModel):
    model_config = ConfigDict(extra="forbid")  # validate_definition() refuses anything else


@register_plugin(RiskAnalyticRegistry)
class MyAnalytic(RiskAnalytic):
    analytic_code = "my_analytic"
    algorithm_version = "1.0.0"
    name_i18n_key = "risk.analytics.myAnalytic.name"
    description_i18n_key = "risk.analytics.myAnalytic.description"
    output_kind = RiskOutputKind.KPI
    supported_scopes = (RiskScopeKind.ASSET, RiskScopeKind.PORTFOLIO)
    supported_modes = (RiskMode.HISTORICAL,)
    params_model = MyAnalyticParams
    min_observations = RISK_MIN_OBSERVATIONS
    series_inputs = RiskSeriesInputs.PRIMARY  # reads the scope's primary series only

    def compute(self, params: MyAnalyticParams, context: RiskExecutionContext) -> RiskComputation:
        dates, returns = require_primary_returns(context)  # raises RiskUnavailableError(DATA_UNAVAILABLE)
        output = ...  # an instance of the output model of output_kind
        return RiskComputation(output=output, method="my_method")
```

1. **Folder.** Create `backend/app/services/risk_plugins/<analytic_code>/`, with the code in
   `plugin.py` and an `__init__.py` that holds the analytic's docstring and nothing else. The
   folder's name must not start with `_` and must not be `base`.
2. **Discovery.** Discovery loads `plugin.py` as
   `backend.app.services.risk_plugins.<analytic_code>.plugin`; there is nothing else to register.
   Import and patch the analytic's names from that module — the package re-exports nothing — and
   keep a helper only this analytic uses beside `plugin.py`, as `_*.py`
   ([Plugin Folder Layout](../../../architecture/patterns/registry_pattern.md#plugin-layout)).
3. **Declaration.** A parameters model with `ConfigDict(extra="forbid")`, every
   [class attribute](plugin_contract.md#class-attributes), and the
   `@register_plugin(RiskAnalyticRegistry)` decorator. A statistical analytic takes
   `min_observations = RISK_MIN_OBSERVATIONS`, never a literal.
4. **Inputs.** Read only the context: `require_primary_returns()` for the scope's aggregate
   series, `prepared_scope_series()` for one series per asset (the weightless family),
   `prepared_asset_returns()` for a single asset such as a benchmark. Declare `series_inputs` when
   the analytic reads the primary series alone (`PRIMARY`) or with a benchmark
   (`PRIMARY_AND_BENCHMARK`).
5. **Refuse, don't crash.** Raise `RiskUnavailableError(code=...)` for anything that is a property
   of the data or of the user's choice, and express an undefined value as `None` plus a warning, or
   as `RiskValueStatus.UNDEFINED`. Anything else that reaches the service is logged and answered
   `failed`.
6. **Output.** Reuse an output model when its shape fits. A new one needs a `RiskOutputKind`
   member, a model whose `kind` is a `Literal` carrying `json_schema_extra={"enum": [...]}`, and a
   place in the `RiskAnalyticOutput` union.
7. **The client types.** A new output model's name also goes in `discriminatedSchemas`, and with its
   kind in `requiredLiteralDiscriminators`, of `frontend/scripts/fix-openapi-discriminators.mjs`, then run `./dev.py api sync`; see
   [API & Frontend Communication](../../../api/overview.md).
8. **Heavy work.** Anything that needs QuantLib, Riskfolio-Lib or long CPU time overrides
   `execute()` and goes through a spawn worker pool, like `simulation` and
   `portfolio_optimization` ([Workers](quant_workers.md#quant)). Never import those libraries in
   the web process.
9. **Words.** Put `risk.analytics.<name>.name` and `.description` in the four languages in the
   analytic's own fragment, `risk_plugins/<analytic_code>/i18n/`. A new analytic needs `--into`,
   because the keys under `risk.analytics` belong to plugins only and `add` will not guess:

    ```bash
    ./dev.py i18n add risk.analytics.myAnalytic.name --en "My analytic" --it "…" --fr "…" --es "…" --into risk_plugins/my_analytic
    ./dev.py i18n add risk.analytics.myAnalytic.description --en "…" --it "…" --fr "…" --es "…" --into risk_plugins/my_analytic
    ```

10. **Warnings.** Every `risk.warnings.*` key the analytic emits belongs to the shared warning
    vocabulary of the `risk` subsystem, where `./dev.py i18n add` writes it without `--into`. Build
    each `RiskWarning` with a literal `message_i18n_key` and an English `message`, and put asset
    ids in `details.asset_ids` so the service can name them
    ([Warnings, Errors and Localization](api.md#localization)).
11. **Find a key.** `./dev.py i18n where <key>` names the file that holds a key, or the one `add`
    would use.
12. **Tests** (paths under `backend/test_scripts/`):
    - pure plugin tests next to the existing ones: `test_services/test_risk_analytics.py` builds
      contexts with `make_context()` and `make_prepared_set()`;
      `test_services/test_risk_asset_set.py` covers the weightless family;
    - add the code to the two pinned catalogue lists,
      `test_registry_discovers_all_deterministic_analytics` in
      `test_services/test_risk_analytics.py` and `test_risk_catalog_requires_auth_and_lists_plugins`
      in `test_api/test_risk_api.py`;
    - a `PRIMARY` or `PRIMARY_AND_BENCHMARK` reader also goes into `PRIMARY_READERS` or
      `PRIMARY_AND_BENCHMARK_READERS` in `test_risk_analytics.py`, and a statistical analytic into
      `FLOOR_ANALYTICS` (its `plugin.py` into `CONSUMERS`) in
      `test_services/test_data_quality_thresholds.py`;
    - a new service test file goes into `RISK_SERVICE_TEST_PATHS` in
      `scripts/test_runner/_backend_services.py`; `./dev.py test check-orphans` lists the test
      files no runner registers;
    - run `./dev.py test services risk-all`, `schemas risk`, `api risk`, and the two gates that
      hold the folder and its keys, `utils gate-plugin-layout` and `utils gate-plugin-i18n-ownership`.
13. **Surface it** (optional). A panel asks for it through `buildBaseAnalytics()` — capability-gated,
    so the code is inert on scopes it does not support — or through an on-demand `runGuarded()`
    ([The Panel Controller](frontend.md#panel-controller)). Co-located Vitest files and the
    `frontend/e2e/portfolio/risk-*.spec.ts` specs cover the UI.
14. **Document it.** A theory page under `financial-theory/technical-analysis/risk-metrics/`, the
    user page of the surface that shows it, and the [analytics table](plugin_contract.md#analytics).

!!! warning "Code-keyed decisions in the service"

    The service keys a few decisions on `analytic_code`; review all three for a new code.

    - `available_observations()` (`risk/results.py`) lists the analytics that count the prepared
      set ([The Observation Gate](request_flow.md#observation-gate)). An analytic that reads one
      series per asset must be added there, or an `asset_set` scope is refused for insufficient
      history before `compute()` runs.
    - `requires_valid_composition()` (`risk/results.py`) lists the current-composition portfolio
      analytics that need valid weights.
    - `stress` has its own branches for the replay window and the hypothetical shock, recognized
      by the predicates of `risk/plan.py` (`is_historical_replay_plan()`, `is_hypothetical_plan()`).

## 🧪 Where the Tests Are {: #tests }

| Area | Files | `./dev.py test …` |
|---|---|---|
| Registry and contract | `test_services/test_risk_registry.py` | `services risk-all` |
| Plugins | `test_services/test_risk_analytics.py`, `test_services/test_risk_asset_set.py` | `services risk-all`, `services risk-asset-set` |
| Orchestration | `test_services/test_risk_service.py` | `services risk-all` |
| Eligibility and exclusions | `test_services/test_risk_eligibility.py`, `test_services/test_risk_exclusion_reasons.py` | `services risk-all` |
| Calendar and series | `test_services/test_market_calendar.py`, `test_services/test_series_preparation.py` | `services risk-all` |
| Simulation, optimization, workers | `test_services/test_risk_simulation.py`, `test_services/test_risk_optimization.py`, `test_services/test_risk_spawn_worker.py` | `services risk-simulation`, `services risk-optimization`, `services risk-workers` |
| The returns by year | `test_services/test_risk_yearly_returns.py` | `services risk-trajectory` |
| The trajectory | `test_services/test_risk_trajectory.py`, `test_services/test_risk_trajectory_portfolio.py`, `test_services/test_risk_trajectory_service.py`, `test_services/test_risk_rolling_windows.py` | `services risk-trajectory`, `services risk-rolling-windows` |
| Metrics against references | `test_services/test_risk_metrics.py`, `test_services/test_risk_metrics_oracle.py` | `services risk-all`, `services risk-oracle` |
| Thresholds and warning wording | `test_services/test_data_quality_thresholds.py`, `test_services/test_risk_warnings_i18n.py` | `services risk-all` |
| Plugin folders and their translations | `test_utilities/test_plugin_layout_gate.py`, `test_utilities/test_plugin_i18n_ownership_gate.py` | `utils gate-plugin-layout`, `utils gate-plugin-i18n-ownership` |
| Schemas | `test_schemas/test_risk_schemas.py` | `schemas risk` |
| API | `test_api/test_risk_api.py` | `api risk` |
| End-to-end | `frontend/e2e/portfolio/risk-analysis.spec.ts`, `risk-lab.spec.ts`, `risk-asset-detail.spec.ts` | `front-portfolio risk`, `front-portfolio risk-lab`, `front-portfolio risk-asset-detail` |

The backend paths are relative to `backend/test_scripts/`.
