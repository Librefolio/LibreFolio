# 📉 Risk Engine

The risk engine measures how a portfolio, a broker, a single asset or a hand-picked selection of
assets has behaved, and how it could behave: drawdowns, Value at Risk, correlations, risk
contributions, benchmark comparisons, stress scenarios and simulations.

It is a **bulk, plugin-based** service behind `/api/v1/risk`. One request names one scope, one
period, one target currency and one mode, and asks up to 32 analytics. The engine prepares the
price series **once**, then runs every analytic in isolation: a refusal or a crash in one never
takes the others down.

This guide is for developers who change the engine, add an analytic or build a surface on top of
it. The mathematics, the user pages and the panels' frontend are linked under [Related](#related).

---

## 🗺️ At a Glance {: #overview }

```mermaid
flowchart LR
    Panel["Risk panels<br/>riskPanelController"] --> Store["riskStore<br/>one flight per key"]
    AIX["AI Export components"] --> Svc
    Store --> API["/api/v1/risk"] --> Svc["RiskService<br/>scope · one preparation · gates"]
    Svc --> Plugins["RiskAnalytic plugins<br/>thread or spawn pool"]
    Plugins --> Result["RiskAnalyticResult<br/>ok · partial · unavailable · failed"]
```

Step by step: [Request Flow](request_flow.md#request-flow).

---

## 🧭 Who Calls It {: #callers }

| Caller | Scope it sends | Entry point |
|---|---|---|
| Dashboard, **Risk** tab | `{kind: "portfolio", broker_ids}`: the brokers of the report on screen (note below) | `levels/RiskLevelsPanel.svelte` |
| Broker Detail, **Risk** tab | `{kind: "portfolio", broker_ids: [id]}` | `levels/RiskLevelsPanel.svelte` |
| Assets page, **Correlation** tab (the *Asset Global* lab) | `{kind: "asset_set", asset_ids: [...]}` | `AssetSetRiskPanel.svelte` |
| Asset Detail, **Risk & Scenarios** tab | `{kind: "asset", asset_id}` | `AssetRiskTab.svelte` → `levels/RiskLevelsPanel.svelte` |
| AI Export drawdown context | Portfolio or broker: the export's brokers (`export_risk_scope`); or an asset; `drawdown_summary` only | `RiskService.execute()` in `backend/app/services/ai_export/components/drawdown_context.py` |
| AI Export risk evidence | `{kind: "portfolio", broker_ids}`: the export's brokers (`export_risk_scope`), `current_composition`, 12 months up to the end of the export period; `risk_contribution`, `historical_var` (95 %, 30 days) and `correlation` in one request; the same scope and window, `historical`: `historical_var` and `historical_kpi` in another | `RiskService.execute()` in `backend/app/services/ai_export/components/risk_evidence.py` |
| AI Export recent volatility | The risk evidence's portfolio scope, `current_composition`, the last 60 calendar days: `risk_contribution`; the same, `historical`: `historical_kpi`; `{kind: "asset_set", asset_ids}` of the holdings measured over 12 months, `historical`, both windows: `asset_set_kpi`; and `asset_eligibility` over both windows | `RiskService.execute()` and `RiskService.asset_eligibility()` in `backend/app/services/ai_export/components/recent_volatility.py` |

Svelte entry points are under `frontend/src/lib/features/risk/`. The AI Export components call
the service in-process ([AI Export Composition](../../../architecture/patterns/ai_export_composition/index.md)).

**The Dashboard's brokers.** The Dashboard sends the brokers the user **owns** with a positive
share, a share never set counting as 100 % (`getOwnedBrokers()`, `frontend/src/lib/stores/reference/brokerStore.ts`),
or the subset the broker filter keeps (`appliedBrokerIds`, `features/portfolio-view/portfolioData.ts`).
The panel (`features/portfolio-view/PortfolioRiskTab.svelte`) mounts only once they are known:
without `broker_ids` the backend would add the editor and viewer brokers too.

---

## 📚 In this guide

- 🗺️ **[Source Map](source_map.md)** — which module does what
- 🔄 **[Request Flow](request_flow.md)** — the steps of `POST /query`, the series read, result statuses
- 🧩 **[The Plugin Contract](plugin_contract.md)** — class attributes, registry, the analytics table, what each level asks
- 🗓️ **[Data Quality and Eligibility](data_quality.md)** — which prices and assets an analysis trusts
- 🎲 **[Simulation and Optimization Workers](quant_workers.md)** — simulation parameters, budgets, pools
- 🌐 **[API and Localization](api.md)** — the four routes, the request, warnings and error wording
- 🎨 **[Frontend Contract](frontend.md)** — `riskStore`, the panel controller, the benchmark
- ➕ **[Adding a Risk Analytic](adding_an_analytic.md)** — the recipe and the tests

---

## 🔗 Related {: #related }

- 📊 [Risk Metrics](../../../../financial-theory/technical-analysis/risk-metrics/index.md) — the theory behind every analytic
- 🎲 [Simulation Modes](../../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md) · 🧪 [Data Quality](../../../../financial-theory/technical-analysis/risk-metrics/data-quality/index.md) · ⏮️ [Historical Replay](../../../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md) · ⚡ [Hypothetical Shock](../../../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- 🔌 [Registry Pattern](../../../architecture/patterns/registry_pattern.md) — the shared plugin discovery
- 🧹 [Cache Registry & Admin](../../../architecture/settings_cache.md) — the `risk_simulation` and `risk_optimization` caches
- 🗃️ [Domain State](../../../frontend/state/domain-state.md) — `riskStore` among the frontend caches
- 🛡️ [Data Quality Banner](../../../frontend/data-quality-banner/index.md) — the banner the lab feeds
- 🖥️ [Risk UI](../../../frontend/components/features/risk-lab/index.md) — the frontend of the Correlation tab and of the Dashboard's Risk tab
- 📘 User manual: [Dashboard Risk tab](../../../../user/dashboard/risk/index.md) · [Correlation tab](../../../../user/assets/correlation/index.md) · [Asset detail](../../../../user/assets/detail/index.md)
