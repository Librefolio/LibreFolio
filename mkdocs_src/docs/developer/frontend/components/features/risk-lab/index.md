# 🧪 Risk UI: Correlation and Dashboard Risk Tabs

These pages cover the **UI rules** of the risk surfaces. They do not repeat the engine: the request flow, the analytics,
the eligibility rules, the panel controller and the benchmark store are in
[Risk Engine](../../../../backend/risk/architecture/index.md); the mathematics is in
[Risk Metrics](../../../../../financial-theory/technical-analysis/risk-metrics/index.md).

| Surface | Scope sent | Component |
|---|---|---|
| **Correlation** tab of the Assets page (the *Asset Global* lab) | `{kind: "asset_set", asset_ids: [...]}`: a hand-picked selection | `AssetSetRiskPanel.svelte` |
| **Risk** tab of the Dashboard and of Broker Detail | `{kind: "portfolio", broker_ids: [...]}` | `levels/RiskLevelsPanel.svelte` |
| **Risk & Scenarios** tab of Asset Detail | `{kind: "asset", asset_id}` | `AssetRiskTab.svelte` → `levels/RiskLevelsPanel.svelte` |

Paths are relative to `frontend/src/lib/features/risk/` unless stated otherwise. The lab never shows an amount of
money: a selection has no weights.

```mermaid
flowchart LR
    A["Assets page<br/>Correlation tab"] --> L["AssetSetRiskPanel"]
    L --> S["Correlation · L1° · moves · L3° · L4°"]
    D["Dashboard / Broker Detail<br/>Risk tab"] --> P["RiskLevelsPanel"]
    X["Asset Detail"] --> P
    P --> V["L1 · moves · L2 · L3 · L4"]
```

## 📑 Pages {: #pages }

- 🧺 **[Lab: Selection and Requests](lab-selection.md)** — the source map, how the selection is built and kept, the
  eligibility verdicts, which request each section sends
- 🕸️ **[Lab: Sections](lab-sections.md)** — the correlation matrix, the loss and move tables, risk and return, the
  replay, notices and frames
- 🛡️ **[Dashboard Risk Tab](dashboard-risk-tab.md)** — the four levels of a portfolio, their hosts, notices and refresh

## 🔗 Related {: #related }

- 📘 **[Correlation Tab](../../../../../user/assets/correlation/index.md)** — the user page
- 📗 **[Risk Tab](../../../../../user/dashboard/risk/index.md)** — the Dashboard's user page
- 📉 **[Risk Engine](../../../../backend/risk/architecture/index.md)** — request flow, analytics, eligibility, controller and benchmark store
- 🧺 **[AssetPickerPanel](../../core-ui/select/asset-picker-panel.md#assetpickerpanel)** — the panel behind the lab's **+**
- 🛡️ **[DataQualityBanner](../../../data-quality-banner/index.md)** — the banner above the sections
- 📊 **[Risk Metrics](../../../../../financial-theory/technical-analysis/risk-metrics/index.md)** — the mathematics
