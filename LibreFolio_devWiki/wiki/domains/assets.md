---
title: "Domain: ASSETS"
category: domain
features: [F-024, F-025, F-026, F-027, F-028, F-029, F-030, F-031, F-032, F-033, F-034, F-035, F-036, F-095, F-114, F-116]
status: stable
mkdocs: "developer/backend/assets/architecture/index.md"
---

# Domain: ASSETS

> LibreFolio's financial instrument catalog — track any asset across a dozen types, fetch prices from multiple providers, and analyse performance with charts and technical signals.

## What it does

An asset in LibreFolio is a financial instrument: a stock, ETF, bond, crypto, commodity, fund, or structured product. Users create assets by searching a multi-provider autocomplete (yfinance and JustETF searched in parallel) that auto-fills the name, currency, type, and sector — or by entering details manually. Once created, a data provider is assigned: yfinance (ticker-based), JustETF (ISIN-based), CSS Scraper (arbitrary web page), or Scheduled Investment (for loans and structured products with predefined payment schedules). The provider assignment form is dynamically rendered from each provider's `params_schema` — no hardcoded UI for each provider type.

Price sync fetches OHLCV data (open, high, low, close, volume) and stores it one record per day. The 5-layer cache system prevents redundant provider calls: a 15-minute cache for history fetches, a 2-minute cache for current price (supporting frontend polling without hammering providers), and separate caches for metadata and search results. Thread isolation ensures sync calls never block the FastAPI event loop — each provider call runs in a dedicated thread with its own event loop, allowing providers to use synchronous I/O libraries directly.

The asset detail page is the richest view in LibreFolio: a full price history chart with the complete signal overlay system (EMA, RSI, MACD, Bollinger, FX pair comparison, asset comparison, benchmarks, measure tool), an inline data editor for adding/correcting prices and events via click, CSV, or form, a provider comparison modal showing differences between provider data and stored data, and a metadata refresh button. Asset events — dividends, splits, interest payments — are displayed as markers on the chart and will be linked to transactions once Phase 7's event-transaction link is complete.

> 2026-11-07 lint: the event-transaction link shipped — [[F-051]] is `implemented` (Phase 7 Part 3, 2026-04-25; «Relink events» via `GET /transactions/event-reconciliation` in 1.3). A fifth provider, Borsa Italiana (`backend/app/services/asset_source_providers/borsa_italiana/`), now sits beside the four named above.

> 2026-12-10 ingest (release 1.4): an asset's description, countries and sectors left the asset for its **profile**
> ([[entities/asset-profile-enrichers]]). The search no longer fills a sector, and «Ask Provider» gives the type,
> currency, name and identifiers only ([[decisions/profile-replaces-classification-params]]). A second plugin family,
> the **enrichers** (justETF, Borsa Italiana, Yahoo Finance, ESMA, CoinGecko), reads the profile weekly and on Realign.
> CoinGecko is also a new price provider. `PATCH /assets` is all or nothing with `POST /assets/validate`, and the Assets
> table edits several assets at once ([[decisions/asset-patch-all-or-nothing-with-validate]]).

## Feature cluster

| Code | Feature | Layer | Role in domain | Status |
|------|---------|-------|----------------|--------|
| [[F-024]] | Asset CRUD | fullstack | core — create/list/edit/delete assets | documented |
| [[F-025]] | Asset Provider Registry (yfinance, JustETF, CSS Scraper, Scheduled Investment) | backend | core — auto-discovered provider plugins | documented |
| [[F-026]] | Asset Provider Assignment (dynamic params form) | fullstack | core — assign provider with dynamic config form | implemented |
| [[F-027]] | Asset Data Sync (price fetch from providers) | fullstack | core — fetch and store OHLCV from providers | implemented |
| [[F-028]] | Asset Search Autocomplete (multi-provider parallel) | frontend | support — parallel search across providers in add modal | implemented |
| [[F-029]] | Asset Metadata Refresh | fullstack | support — re-fetch name, sector, currency from provider | documented |
| [[F-030]] | Asset Price History (OHLCV store/query) | backend | core — daily OHLCV storage and range query | implemented |
| [[F-031]] | Asset Events (DIVIDEND, SPLIT, INTEREST, etc.) | fullstack | core — event markers linked to price history | implemented |
| [[F-032]] | Asset List View (dual view: card + table) | frontend | display — card grid + DataTable, toggle persisted | implemented |
| [[F-033]] | Asset Detail Page (chart, signals, editor) | frontend | display — full chart + signals + inline editor | implemented |
| [[F-034]] | Scheduled Investment Provider (synthetic yield) | backend | support — loan/structured product price synthesis | implemented |
| [[F-035]] | CSS Scraper Provider (arbitrary web scraping) | backend | support — scrapes any web page for a price | implemented |
| [[F-036]] | Provider Comparison Modal (diff provider vs DB) | frontend | support — shows diff between provider data and stored data | documented |
| [[F-095]] | Asset Delete — Transaction Count Link | fullstack | support — a blocked delete shows the transaction count and links to them | documented |
| [[F-114]] | Benchmark assets (a switch that offers an asset as a comparison benchmark) | fullstack | support — `is_benchmark` flag, offered in comparison pickers | implemented |
| [[F-116]] | Coupon calendar (a bond's payments, in its Profile tab) | fullstack | display — counted from the profile at every read (1.5) | implemented |

## Architecture at a glance

```mermaid
graph TD
    Search[F-028 Search Autocomplete<br/>parallel: yfinance + JustETF] -->|auto-fill| Modal[F-024 Asset CRUD<br/>AssetModal.svelte]
    Modal -->|POST /assets| AssetDB[(Asset table)]
    AssetDB --> ProvAssign[F-026 Provider Assignment<br/>dynamic params_schema form]
    ProvAssign -->|assign| ProvRegistry[F-025 Provider Registry<br/>AssetProviderRegistry]
    ProvRegistry --> YF[yfinance<br/>ticker AAPL]
    ProvRegistry --> JustETF[JustETF<br/>ISIN IE00B4L5Y983]
    ProvRegistry --> CSS[F-035 CSS Scraper<br/>URL + selector]
    ProvRegistry --> SchedInv[F-034 Scheduled Investment<br/>synthetic from schedule]
    ProvAssign -->|POST /assets/prices/sync| SyncSvc[F-027 Sync Service<br/>thread-isolated calls]
    SyncSvc -->|5-layer TTL cache| Cache[F-061 Provider Cache<br/>15min history / 2min current]
    Cache -->|miss| Provider[Provider call<br/>per thread, own event loop]
    Provider -->|OHLCV| PriceDB[(PriceHistory table<br/>F-030, one/day)]
    Provider -->|events| EventDB[(AssetEvent table<br/>F-031)]
    PriceDB --> Detail[F-033 Asset Detail Page]
    EventDB --> Detail
    Detail --> Chart[F-023/F-037 Signal Chart]
    Detail --> Editor[F-071 EditBuffer pattern<br/>pending rows, bulk save]
    Detail --> Compare[F-036 Provider Comparison]
    FXGraph[F-020 FX Conversion Graph] --> SyncSvc
    PriceDB --> FIFO[F-056 FIFO]
```

## Key decisions that shaped this domain

- [[decisions/provider-registry-decision]] — `@register_provider` decorator means adding a new data source is a single-file operation; no manual configuration or startup registration needed.
- [[decisions/scheduled-investment-redesign]] — the Scheduled Investment provider was redesigned as a **pure deterministic engine** with no DB access: given a schedule definition, it computes the full synthetic price series on demand. This eliminated a class of stale-data bugs from the earlier design.
- [[decisions/three-phase-pipeline]] — bulk sync operations use a PREPARE→FETCH→PERSIST pattern with per-task sessions to avoid the "transaction is closed" SQLAlchemy error that occurs when concurrent tasks share an async session.
- [[decisions/data-editor-unification]] — the inline data editor was unified into a generic `DataEditor` component set shared by both the FX and Asset detail pages, eliminating duplicated logic for click-to-edit, CSV import, and bulk save.
- [[decisions/price-currency-hard-reject]] — Phase 7 Part 3: hard-400 on any price-currency mismatch in `upsert_prices_bulk`; HTTP 409 on `Asset.currency` PATCH while price/event history exists.
- [[decisions/policy-d-currency-wipe]] — when the user accepts the 409, currency change is destructive: prices + events wiped symmetrically, transactions preserved with `asset_event_id = NULL`. Pre-confirm snapshots via [[entities/backup-router]] (`/api/v1/backup/asset/{id}/{prices,events}`).
- [[decisions/asset-event-saves-all-or-nothing]] — release 1.3, decisions 20–23. An events save is one transaction that refuses whole and says where. «+ New event» never overwrites (409 `EVENT_EXISTS`). The `DELETE` names its asset, and the editor's deletions travel inside its save. An unknown type is refused, and the stored ones are repaired by a post-migration fix.
- [[decisions/profile-replaces-classification-params]] — description, countries and sectors are profile voices (1.4).
- [[decisions/profile-row-rules-one-datum-per-day]] — a profile row only for a change, one datum per day per source.
- [[decisions/enricher-reads-realign-sync-and-join]] — the read paths, the one-hour cache and joined reads.
- [[decisions/enricher-recognition-seeded-by-price-source]] — use the data you have, then search, then let the user edit.
- [[decisions/asset-patch-all-or-nothing-with-validate]] — bulk asset edit saves whole or nothing, with a dry run.

**Release 1.5, in preparation**

- [[entities/coupon-calendar]] — when a bond pays and how much, never stored.
- [[decisions/asset-list-filters-in-the-address]] — the filters of the Assets page live in its address.
- [[decisions/split-ratio-suggested-as-the-file-implies]] — the ratio proposed for a split found by an import.
- [[decisions/icons-served-by-the-instance]] — the browser never asks another site for an asset's or a broker's icon.
- [[entities/risk-trajectory]] — risk and return over time in the lab of the Correlation tab ([[F-112]]).

## Known problems / limitations

- [[problems/asset-sync-transaction-closed]] — bulk asset sync previously failed with "This transaction is closed" under concurrent commits on a shared session; resolved by per-task session isolation (three-phase pipeline).
- [[problems/asset-list-500-provider-input-type]] — asset list endpoint returned 500 when an asset had `ProviderInputType.AUTO_GENERATED`; resolved by correcting the enum mapping in `FAinfoResponse`.
- [[problems/asset-currency-mismatch]] — asset price currency may differ from `Asset.currency` (e.g. a EUR-denominated ETF with prices returned in USD by yfinance); per-row currency column added in 2026-04 (still present as forensic canary), now superseded at the API contract level by [[decisions/price-currency-hard-reject]].
- [[problems/assets-wipe-error-attr-mismatch]] — Policy D wipe handlers used non-existent `e.code` attribute; fixed in G-batch6 (one residual occurrence flagged).
- [[problems/babel-currency-symbol-echo]] — `normalize_currency` echoed unknown garbage via babel; fixed via strict pycountry lookup in G-batch7.
- [[problems/provider-event-dated-today-not-synced]] — a sync reads the history up to yesterday, and today's point (the current value) carries no events: a provider event dated today arrives with the first sync of a later day. Open.
- [[problems/read-join-green-by-chance-across-workers]] — tests assumed two requests meet in one server process; the
  read cache and join are per uvicorn worker. Resolved (87 B5c).
- [[problems/route-reuse-kept-the-previous-record]] — going from one asset to another kept the first one's data. Resolved (1.5).
- [[problems/yahoo-bars-dated-one-day-early-east-of-utc]] — bars of exchanges east of UTC were stored one day early. Resolved.

## What comes next

- [[F-051]] Transaction ↔ AssetEvent Link — Phase 7: link `AssetEvent` records (dividends, splits) to `Transaction` records for accurate income tracking.
  *2026-11-07 lint: shipped — `implemented` since Phase 7 Part 3 (2026-04-25).*
- [[F-029]] Metadata Refresh — already implemented but not yet documented; mkdocs page planned.
  *2026-11-07 lint: shipped — documented in `mkdocs_src/docs/user/assets/create-edit/index.en.md`.*
- [[F-036]] Provider Comparison Modal — already implemented; mkdocs page planned.
  *2026-11-07 lint: shipped — documented in `mkdocs_src/docs/user/assets/create-edit/index.en.md` («Check the provider's data»).*
- [[F-094]] Sync Date Range Dialog — let users choose the historical range when syncing.
- [[F-096]] Scheduled Investment — Decoupled Frequencies + Anchor Day — idea for finer-grained schedule control.

## See also

- [[connections/assets-connections]] — the dependency graph and the cross-layer handoffs of the asset features
- [[workflows/asset-onboarding-flow]] — an asset end to end, from its database record to provider, sync and view

## Where this comes from

- Release 1.4: [[sources/projects-68-82-87-62-65-asset-profile-2026-12]], [[sources/project75-76-fx-and-price-sources-1-4]].
- Release 1.5: [[sources/release15-profile-timeline-2026-12]].
- Phase 6, 2026-04: [[sources/phase06-step2-providers]] (CSS and scheduled providers), [[sources/phase06-step4-plana]] (the detail page), [[sources/phase06-step4-planc]] (conversion and provider cache).

## Source files

| Role | Path |
|------|------|
| Primary mkdocs | `mkdocs_src/docs/developer/backend/assets/architecture/index.md` |
| Asset events mkdocs | `mkdocs_src/docs/developer/backend/assets/events/index.md` |
| Database pricing mkdocs | `mkdocs_src/docs/developer/architecture/database/assets_pricing.md` |
| User assets docs | `mkdocs_src/docs/user/assets/` |
| Scheduled investment docs | `mkdocs_src/docs/developer/backend/assets/provider_scheduled_investment.md` |
| Asset API | `backend/app/api/v1/assets/` |
| Asset service + abstract base | `backend/app/services/assets/` |
| Asset providers | `backend/app/services/asset_source_providers/` |
| DB models (Asset, PriceHistory, AssetEvent) | `backend/app/db/models/` |
| Asset pages | `frontend/src/routes/(app)/assets/` |
| Asset components | `frontend/src/lib/features/assets/` |
| Enricher plugins | `backend/app/services/enricher_providers/` |
| Enricher core | `backend/app/services/enrichers/` |
| Profile catalogue, store, freshness | `backend/app/services/assets/profile/` |
| Type family, INDEX rule | `backend/app/services/assets/type_rules.py` |
