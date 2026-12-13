---
title: "Domain: FX (Foreign Exchange)"
category: domain
features: [F-015, F-016, F-017, F-018, F-019, F-020, F-021, F-022, F-023]
status: stable
mkdocs: "developer/backend/fx/architecture/index.md"
---

# Domain: FX (Foreign Exchange)

> LibreFolio's currency intelligence layer — tracks exchange rates from 24 central banks (four until 1.3; 20 added in 1.4, project 75), handles any pair through triangulation, and exposes rate history as interactive charts.

## What it does

The FX domain solves a concrete problem for international investors: their assets are priced in one currency, their account is denominated in another, and they may hold assets across a dozen currencies simultaneously. LibreFolio manages this by letting users configure currency pairs (e.g. EUR/USD, USD/JPY) and sync historical rates from central bank feeds — ECB for EUR, FED for USD, BOE for GBP, SNB for CHF. Rates are stored one record per day (the daily-point policy shared with asset prices), and the full history is displayed as a chart with the same signal overlay system used by asset charts.

Multi-provider fallback means no single central bank outage breaks your data. Each pair can have multiple providers assigned with a priority ordering; sync tries them in order and moves on if one fails. Exotic pairs not covered by any central bank (e.g. SGD/SEK) can still exist in the system — the MANUAL sentinel provider is automatically assigned, allowing users to enter rates manually via the inline data editor on the FX detail page.

The most architecturally significant feature of this domain is currency triangulation. Rather than requiring an explicit pair for every combination (which would be combinatorially explosive), LibreFolio builds a directed graph from the configured pairs. If EUR/USD and USD/JPY are configured, EUR/JPY can be computed in two hops without an explicit pair. This conversion graph is the engine behind asset-price display in the user's chosen currency, portfolio NAV aggregation, and all cross-currency calculations in the CALCULATIONS domain.

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-015]] | FX Provider Registry (ECB, FED, BOE, SNB + 20 banks since 1.4) | backend | core — 24 central bank providers auto-discovered (four until 1.3) | documented |
| [[F-016]] | FX Pair CRUD | fullstack | core — create/list/edit/delete currency pairs | documented |
| [[F-017]] | FX Rate Sync (fetch from central banks) | fullstack | core — pulls historical rates from configured providers | documented |
| [[F-018]] | FX Multi-Provider Fallback (priority chain) | backend | core — resilient sync across multiple providers per pair | implemented |
| [[F-019]] | MANUAL Sentinel Provider (auto-insert/remove) | backend | support — handles exotic pairs with no real provider | implemented |
| [[F-020]] | FX Currency Conversion Graph (triangulation) | fullstack | core — enables cross-pair conversions via graph traversal | implemented |
| [[F-021]] | FX List View (dual view: card + table) | frontend | display — card grid + DataTable, toggle persisted | documented |
| [[F-022]] | FX Detail Page (rate history, provider mgmt) | frontend | display — full history chart + inline rate editor | documented |
| [[F-023]] | FX Chart & Signal Overlay | frontend | display — rate history chart with signal library | documented |

## Architecture at a glance

```mermaid
graph TD
    User -->|POST /fx/providers/routes| PairDB[(FxConversionRoute<br/>FxRate DB)]
    PairDB --> Sync[F-017 Sync]
    Sync -->|priority 1| ECB[ECB provider<br/>EUR base, SDMX JSON]
    Sync -->|fallback| FED[FED provider<br/>USD base, FRED CSV]
    Sync -->|fallback| BOE[BOE provider<br/>GBP base, IADB CSV]
    Sync -->|fallback| SNB[SNB provider<br/>CHF base, JSON]
    Sync -->|fallback| MORE[20 more banks, 1.4<br/>BDI, BCB, NORGES, …]
    Sync -->|auto-insert| MANUAL[F-019 MANUAL sentinel<br/>exotic pairs]
    ECB -->|on success| RateDB[(FxRate table<br/>one record/day)]
    FED --> RateDB
    BOE --> RateDB
    SNB --> RateDB
    MORE --> RateDB
    MANUAL -->|user enters| RateDB
    RateDB --> ConvGraph[F-020 Conversion Graph<br/>directed graph traversal]
    ConvGraph -->|triangulation| AssetPrices[F-024 Asset prices<br/>in user currency]
    ConvGraph -->|/fx/currencies/convert| DASH[F-054 Dashboard NAV]
    RateDB --> FXList[F-021 FX List View]
    RateDB --> FXDetail[F-022 FX Detail Page]
    FXDetail --> FXChart[F-023 FX Chart<br/>+ Signal Overlay]
    FXChart --> SignalLib[F-037 Signal Library<br/>EMA, RSI, Bollinger...]
```

## Key decisions that shaped this domain

- [[decisions/manual-fx-sentinel]] — MANUAL is a sentinel, not a real provider: it exists only when no real provider covers a pair, is automatically managed (inserted/removed/reinstated) by the system, and is hidden from the UI provider list. This keeps the UX simple while ensuring no pair is ever left without a mechanism for rate entry.
- [[decisions/fx-sync-pair-based]] — FX sync was redesigned from a currency-list approach (GET with query params) to a pair-based POST model. This broke backward compatibility but aligned with the data model and enabled proper multi-provider assignment per pair.

> 2026-11-07 lint: today's routes (`backend/app/api/v1/fx/`) — pairs are conversion routes under
> `GET|POST|DELETE /fx/providers/routes`; sync, rate upsert/delete, convert, signals and period changes sit under
> `/fx/currencies/...` (`POST /fx/currencies/sync`, `POST /fx/currencies/convert`). The diagram above uses these names.
- [[concepts/central-bank-fx-plugin-rules]] — 1.4: 20 more central banks, self-contained plugins under common rules.
- [[decisions/fx-route-search-shortest-plus-next-level]] — 1.4: the route window and the search in a Web Worker.
- [[decisions/plugin-settings-groups-readiness-allow-lists]] — 1.4: `LIBREFOLIO_FX_PROVIDERS_ENABLED`, MANUAL always on.

## Known problems / limitations

Fixed in 1.4: [[problems/fed-boe-fx-rates-wrong-direction-and-series]] and
[[problems/fx-route-stored-another-providers-rate]] (stored rows are not rewritten: a sync over «All» repairs them).
Accepted: [[problems/fx-backward-fill-unbounded-stale-rates]]. Open at 10/12/2026: the live checks of BANXICO and BOK
with a real key.

## What comes next

- [[F-094]] Sync Date Range Dialog — let users choose the historical range when syncing a pair (currently syncs a fixed horizon from the provider's data).
- [[F-089]] FX Provider Per-Plugin Documentation — dedicated mkdocs pages per central bank provider, including data quality notes and coverage gaps. *Delivered on 2026-06-19: `user/fx/providers/` and `developer/backend/fx/providers/` (lint 2026-10-12).*

## See also

- [[connections/fx-connections]] — the dependency graph and the cross-layer handoffs of the FX features

## Source files

| Role | Path |
|------|------|
| Primary mkdocs | `mkdocs_src/docs/developer/backend/fx/architecture/index.md` |
| FX configuration mkdocs | `mkdocs_src/docs/developer/backend/fx/configuration/index.md` |
| FX providers list mkdocs | `mkdocs_src/docs/developer/backend/fx/providers/index.md` |
| FX plugin guide | `mkdocs_src/docs/developer/architecture/patterns/fx_plugin_guide.md` |
| Conversion chain algorithm | `mkdocs_src/docs/developer/frontend/fx-chain-algorithm.md` |
| User FX docs | `mkdocs_src/docs/user/fx/` |
| FX API | `backend/app/api/v1/fx/` |
| FX service + abstract base | `backend/app/services/fx/` |
| FX providers | `backend/app/services/fx_providers/` |
| DB models (FxRate, FxConversionRoute) | `backend/app/db/models.py` |
| FX pages | `frontend/src/routes/(app)/fx/` |
| FX store registry | `frontend/src/lib/features/fx/fxStoreRegistry.ts` |
| Currency graph store | `frontend/src/lib/stores/currencyGraphStore.ts` |
