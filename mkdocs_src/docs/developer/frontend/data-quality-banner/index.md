# 🛡️ DataQualityBanner Component

`DataQualityIssue` is the one model for data quality problems — a missing price, a missing FX rate, an incomplete NAV —
and `DataQualityBanner` the one component that draws them, on the Dashboard 📊, Asset Detail 📈 and FX Detail 💱. Every
page shares the same issue model, the same rendering and the same call-to-action (CTA) mechanism.

```mermaid
flowchart TD
    Engine["⚙️ build_data_quality_report"] -->|"issues"| API["📡 POST /portfolio/report"]
    API -->|"summary.data_quality"| View["📊 PortfolioView"]
    View -->|"grouped"| Banner["🛡️ DataQualityBanner"]
    Detail["📈 Asset / FX detail<br>(client-side issues)"] -->|"flat"| Banner
    Banner -->|"onaction"| Owner["🖱️ the page's handler"]
```

---

## 📁 File mapping

| File | Role |
|------|------|
| 🐍 `backend/app/schemas/portfolio/data_quality.py` | `IssueCode`, `IssueSeverity`, `IssueDomain`, `DataQualityIssue`, `DataQualityReport` |
| ⚙️ `backend/app/services/financial_math/portfolio/data_quality.py` | `build_data_quality_report()`: portfolio issues from the engine's daily states; `DerivedViewsBuilder.build_data_quality_report()` (`derived_views.py`) passes its daily states to it |
| 📊 `backend/app/services/portfolio/summary.py`, `report.py` | `get_summary()` / `get_report()`: collect the missing FX pairs and the assets without cost basis, with an invalid split ratio or a non-ISO currency, then call `build_data_quality_report()` |
| 🎨 `frontend/src/lib/components/ui/feedback/DataQualityBanner.svelte` | The component, `grouped` and `flat` modes |
| 🎨 `frontend/src/lib/components/ui/feedback/DataQualityIssueActions.svelte`, `dataQualityCta.ts` | One issue's action as a banner offers it (`placement="head"` / `"items"`); `fixShape()`, `assetTargets()`, `ctaLabel()`, `ctaIcon()`. Shared with the lots panel's `LotDataQualityBanner` |
| 🖱️ `frontend/src/lib/features/portfolio-view/portfolioBannerActions.svelte.ts`, `PortfolioBanners.svelte`, `BannerFxPairDialog.svelte` | `PortfolioBannerActions`: what the buttons do; the banner and the dialog that adds a pair. The portfolio view and the lots panel each build one |
| 🌐 `frontend/src/lib/i18n/dataQuality/{en,it,fr,es}.json` | The `dataQuality.*` namespace, one source of the generated catalogue (see [Internationalization](../i18n/index.md)) |

---

## 📚 Sub-pages

- 🧩 **[Component Modes and Severity](component.md)** — `grouped` and `flat`, the layout of a category, the severity rule
- 🖱️ **[CTA System](cta.md)** — each action, who handles the click, Sync rates and Sync prices
- 🏷️ **[Issue Codes](issue-codes.md)** — every code with its severity and CTA, and how to add one
- ⚖️ **[Portfolio Issue Rules](rules.md)** — how each portfolio issue is decided, where missing FX pairs come from
- 🧪 **[Manual Testing and Debugging](manual-testing.md)** — how to trigger each issue, the payload to inspect
- ✅ **[Test Coverage](tests.md)** — backend and E2E suites
