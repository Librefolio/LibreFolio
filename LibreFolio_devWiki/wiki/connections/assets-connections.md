# Asset Feature Connections

> Dependencies and relationships between Asset domain features.
> See [[connections/dependency-graph]] for the full project view.
> The domain narrative is [[domains/assets]]; the end-to-end steps are [[workflows/asset-onboarding-flow]].

---

## Dependency Graph

```mermaid
graph TD
  F024[F-024 Asset CRUD] --> F026[F-026 Provider Assignment]
  F025[F-025 Asset Provider Registry<br/>yfinance/JustETF/CSS/Scheduled] --> F026
  F026 --> F027[F-027 Asset Data Sync]
  F027 --> F030[F-030 Price History]
  F024 --> F028[F-028 Search Autocomplete]
  F025 --> F028
  F024 --> F029[F-029 Metadata Refresh]
  F030 --> F033[F-033 Asset Detail Page]
  F031[F-031 Asset Events] --> F033
  F037[F-037 Signal Library] --> F033
  F024 --> F032[F-032 Asset List View]
  F036[F-036 Provider Comparison] --> F033
  F034[F-034 Scheduled Investment Provider] --> F025
  F035[F-035 CSS Scraper Provider] --> F025
  F020[F-020 FX Conversion Graph] --> F027
  F030 --> FIFO[F-056 FIFO Calculation]
  F031 --> F051[F-051 TX↔AssetEvent Link]
```

---

## Key Dependency Chains

- **Price chain**: F-024 (create asset) → F-026 (assign provider) → F-027 (sync) → F-030 (stored) → F-033 (displayed)
- **Event chain**: F-027 sync run → provider emits events → F-031 stored → displayed as markers in F-033 chart → linked to transactions via [[F-051]]
- **Search-to-create**: F-028 (search providers in parallel) → auto-fills F-024 create form + auto-suggests F-026 provider assignment
- **Scheduled investment**: F-034 is both an asset type AND a provider — it generates synthetic price series from a schedule definition

---

## Cross-Layer Handoffs

| Backend | Interface | Frontend |
|---------|-----------|----------|
| [[F-025]] Provider list | `GET /api/v1/assets/provider` | [[F-026]] Provider Assignment Section |
| [[F-025]] Provider search | `GET /api/v1/assets/provider/search` | [[F-028]] Search Autocomplete |
| [[F-024]] Asset CRUD | `GET/POST/PATCH/DELETE /api/v1/assets` (+ `GET /api/v1/assets/query`) | [[F-032]] List, [[F-033]] Detail |
| [[F-027]] Sync | `POST /api/v1/assets/prices/sync` (bulk) | [[F-033]] Detail page sync button |
| [[F-029]] Metadata refresh | `POST /api/v1/assets/provider/probe` (operation `metadata`) | [[F-033]] Detail page |
| [[F-030]] Price history | `POST /api/v1/assets/prices/query` | [[F-033]] Chart data |
| [[F-031]] Events | `GET /api/v1/assets/events`, `POST /api/v1/assets/events/query` | [[F-033]] Event markers |
| [[F-036]] Provider comparison | `POST /api/v1/assets/provider/probe` (operation `metadata`) | [[F-036]] Comparison modal |

> 2026-11-07 lint: endpoints realigned with `backend/app/api/v1/assets/` — the per-asset `/{id}/...` routes became bulk
> routes under `/assets/prices`, `/assets/events` and `/assets/provider`; the single metadata refresh was removed in
> `94120b65e`, and metadata is now fetched through the provider probe.

---

## Provider Registry — Auto-Discovery

All asset providers use the **Provider Registry Pattern** ([[F-059]]): decorated with `@register_provider(AssetProviderRegistry)`, auto-discovered at startup, no manual registration needed. `params_schema` property drives dynamic forms in [[F-026]].

| Provider | Code | Has search | Has params_schema |
|----------|------|-----------|------------------|
| yfinance | `yfinance` | ✅ | ❌ |
| JustETF | `justetf` | ✅ | ✅ (currency) |
| CSS Scraper | `css_scraper` | ❌ | ✅ (current_css_selector, currency, decimal_format, …) |
| Borsa Italiana | `borsa_italiana` | ✅ | ✅ (language, codice_fondo, mic, platform) |
| Scheduled Investment | `scheduled_investment` | ❌ | ✅ (complex schedule schema) |
| mockprov | `mockprov` | ✅ | ❌ (test only, hidden from UI) |

---

## mkdocs Coverage

| Feature | mkdocs page |
|---------|------------|
| [[F-024]] Asset CRUD | `mkdocs_src/docs/user/assets/index.en.md` ✅ |
| [[F-024]] Create/Edit | `mkdocs_src/docs/user/assets/create-edit/index.en.md` ✅ |
| [[F-025]] Providers | `mkdocs_src/docs/user/assets/providers/` ✅ |
| [[F-033]] Detail | `mkdocs_src/docs/user/assets/detail/` (partial) |
| [[F-026]]-[[F-031]], [[F-034]]-[[F-036]] | ❌ Not yet documented |

## Key source files

| Role | Path |
|------|------|
| Asset API | `backend/app/api/v1/assets/` |
| Asset service / abstract base | `backend/app/services/assets/` |
| DB model (Asset, PriceHistory, AssetEvent) | `backend/app/db/models.py` |
| Asset pages | `frontend/src/routes/(app)/assets/` |
| Asset components | `frontend/src/lib/features/assets/` |
| mkdocs | `mkdocs_src/docs/developer/backend/assets/architecture/index.md` |
