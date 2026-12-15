# 💰 Asset Pricing & Metadata Architecture

The Asset system manages financial instruments (stocks, ETFs, bonds, crypto…), fetches their prices from external
providers, stores them, and keeps their metadata.

```mermaid
flowchart LR
    P["Provider plugins"] --> B["call_provider()<br/>one boundary"]
    B --> R["refresh.py<br/>sync"]
    B --> L["live quotes"]
    R --> DB[("price_history<br/>asset_events")]
    L --> DB
    DB --> Q["price_query.py<br/>DB-only reads"]
    Q --> C["charts, risk,<br/>AI Export"]
```

## 📚 Sub-pages

- 🔄 **[Sync Pipeline](sync.md)** — PREPARE → FETCH → PERSIST, today's point, the days a provider sends that are set
  aside, dates on the exchange's own day.
- ✍️ **[Price Writes](price-writes.md)** — the field-by-field merge, the digit, date and currency checks, the dates a
  write leaves out.
- 📊 **[Price Query](price-query.md)** — the DB-only read, its ceiling and caps, backward fill, the series read by
  observation.
- 🗜️ **[Sampled Price Series](sampling.md)** — one point a week or a month for a compact chart, signals included.
- 📅 **[Fixed-Period Changes](period-changes.md)** — the 1D … 5Y changes and the whole-range Δ of the Assets page.
- 💹 **[Current Quotes](current-quotes.md)** — live quotes, the database fallback, today's OHLC row, bulk reads.
- 🔌 **[Provider Calls](provider-calls.md)** — pauses after «too many requests», the probe, the interactive search,
  the caches.
- ✏️ **[Asset Patch](asset-patch.md)** — the all-or-nothing bulk edit of assets.
- 🌐 **[API Endpoints](endpoints.md)** — the asset, provider, price and event endpoints in a few tables.

## 📦 Package Layout and Imports

Asset pricing services live in `backend/app/services/assets/`. Each module owns one responsibility:

| Module | Responsibility |
|--------|----------------|
| `base.py` | The provider contract: `AssetSourceProvider`, `AssetSourceError`, history start-date types, the OHLC guard; `AssetRateLimitedError` and the helpers that recognise a «too many requests» refusal (`rate_limited_from_response()`, `rate_limited_from_exception()`, `raise_if_rate_limited()`) |
| `core.py` | Shared infrastructure: the five caches, `configured_provider()`, the call boundary `call_provider()` and its thread runner `_run_provider_in_thread()`, cache keys, provider-parameter hashing, error sanitization ([Provider Calls](provider-calls.md)) |
| `registry.py` | `AssetProviderRegistry`, which discovers the plugins in `backend/app/services/asset_source_providers/` |
| `provider_policy.py` | The search `tier` and `search_priority` of each plugin, overridden by `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` and `LIBREFOLIO_ASSET_PROVIDERS_ORDER` (read at every call); `provider_tier()`, `provider_priority()`, `search_rank()`, `search_order()` |
| `provider_management.py` | Provider assignment, removal and lookup; the data a parametric change or a removal deletes ([Parametric Provider Change](../events/provider_change.md#parametric-provider-change), [Provider Removal](../events/provider_change.md#provider-removal)); their dry run `provider_change_impact()`; the probe |
| `split_guard.py` | The `SPLIT`s a provider change or removal would delete that have linked incoming adjustments without a cost (`splits_with_costless_adjustments()`, `adjustments_count()`): the 409 of both, and the dry run's `blocking_splits` |
| `event_links.py` | The transactions linked to asset events, as a refusal names them: `visible_transaction_ids()` (only those on a broker the caller can access) and `events_with_linked_transactions()` |
| `currency_change.py` | What a currency change deletes: the prices and every event except the `SPLIT`s, unlinking their transactions; never refused ([Market-Data Wipe](../events/currency_change.md#market-data-wipe)) |
| `price_store.py` | Price upserts and deletes, their checks and bounded write chunks; `count_stored_prices()`, behind `POST /assets/prices/stored-count` ([Price Writes](price-writes.md)) |
| `event_store.py` | Event upserts and deletes scoped to one asset, and the event reads behind `/assets/events` |
| `price_query.py` | DB-only history and event reads, backward fill, FX and signals; the current-price lookup and today's OHLC write-back ([Price Query](price-query.md), [Current Quotes](current-quotes.md)) |
| `observed_prices.py` | The query's series built by observation, converted once per stretch ([Series Read by Observation](price-query.md#price-query-observation)) |
| `price_sampling.py` | The pure step rule of a sampled series ([Sampled Price Series](sampling.md)) |
| `bulk_current.py` | The current values of providers that read in bulk ([Current Values Read in Bulk](current-quotes.md#bulk-current-reads)) |
| `period_changes.py` | The fixed-period changes and the whole-range change ([Fixed-Period Changes](period-changes.md)) |
| `refresh.py` | The provider-driven price refresh, PREPARE / FETCH / PERSIST ([Sync Pipeline](sync.md)) |
| `crud.py` | `AssetCRUDService`: the asset create and delete; the list, the patch and the merge are its mixins below |
| `crud_list.py` | `list_assets()`, the asset list and its filters |
| `crud_patch.py` | The all-or-nothing `patch_assets_bulk()` and its checks ([Asset Patch](asset-patch.md)) |
| `crud_merge.py` | `merge_assets()`, one asset folded into another |
| `crud_profile.py` | The profile voices and enricher bindings a create or a patch writes |
| `type_rules.py` | Pure rules of the asset type: `asset_type_family()` (`ETF_*` → `ETF`, `CROWDFUND_*` → `CROWDFUND`), `family_changed()`, `type_allows_transactions()` (only `INDEX` forbids them), `classify_type_change()` |
| `search.py` | Cross-provider batch and SSE search, query caching, link-finder fallback, URL resolution ([Interactive Search Stack](provider-calls.md#interactive-search)) |
| `web_link_finder.py` | The last-resort web lookup of `search.py` ([Asset Search & Link-Finder](../search_link_finder.md)) |
| `manager.py` | `AssetSourceManager`, composed from six operation mixins: `ProviderManagementOperations`, `PriceStoreOperations`, `CurrencyChangeOperations`, `EventStoreOperations`, `PriceQueryOperations`, `RefreshOperations` |
| `reward_values.py` | The value on receipt of a reward in kind: the asset's close of that day, per unit, in the price's currency; behind `POST /assets/prices/reward-values` |
| `profile/` | The asset profile: `catalogue.py` (its voices and their stored form), `freshness.py` (how fresh «now» is for volatile voices), `store.py` (a voice written only when it changes, read as steps) |
| `market_calendar.py` | Market holidays and the rule that tells a stored carry from a quote ([Market Calendar](../../risk/architecture/data_quality.md#market-calendar)) |

These are behavioural boundaries, not only file boundaries: `refresh.py` orchestrates remote acquisition,
`price_store.py` and `event_store.py` own persistence, and `price_query.py` owns database reads plus the separate
live-quote path.

!!! info "Import from the defining module"

    `backend/app/services/assets/__init__.py` holds only a docstring: the package re-exports nothing. Import the
    provider base class and error from `backend.app.services.assets.base`, `AssetSourceManager` from `…assets.manager`,
    `AssetCRUDService` from `…assets.crud`, `AssetSearchService` from `…assets.search`. The thread runner and every
    cache patch point live in `…assets.core`.

## 🧱 Core Components

### 1️⃣ `AssetSourceProvider` (Plugin Base Class)

The abstract base class of every pricing plugin, in `backend/app/services/assets/base.py`. Each provider registers
itself with `@register_provider(AssetProviderRegistry)`. The main members (the full contract is in the
[Asset Plugin Guide](../../../architecture/patterns/asset_plugin_guide/index.md)):

| Property / Method | Required | Default | Description |
|---|---|---|---|
| `provider_code` | ✅ | — | Unique identifier (e.g. `"yfinance"`) |
| `provider_name` | ✅ | — | Human-readable name |
| `test_cases` | ✅ | — | Test data for automated testing |
| `test_search_query` | ✅ | — | Search query for tests (`None` if search is unsupported) |
| `get_current_value()` | ✅ | — | Latest price → `FACurrentValue` |
| `get_history_value()` | ✅ | — | Historical OHLCV → `FAHistoricalData` |
| `validate_params()` | ✅ | no-op | Validates the provider-specific configuration |
| `params_schema` | — | `[]` | Schema of the dynamic form in the frontend |
| `get_asset_url()` | — | `None` | URL of the provider's page for this asset |
| `resolvable_url_domains` | — | `[]` | Domains `resolve_url` accepts; non-empty means `supports_url_resolution` |
| `resolve_url(url)` | — | `None` | Interactive search: a provider page URL → one search-item dict, a list, or `None` |
| `accepted_identifier_types` | — | `[TICKER, ISIN]` | Input types the provider accepts |
| `supports_history` | — | `True` | `False` for current-price-only providers |
| `supports_bulk_current` | — | `False` | Prices many assets with one call, in chunks of `bulk_current_max_items` (100) ([Current Values Read in Bulk](current-quotes.md#bulk-current-reads)) |
| `current_min_refresh_seconds` | — | `None` | How long a current value stays fresh; two minutes when `None` |
| `calls_external_service` | — | `True` | Counted against the instance call limit ([Provider Pauses](provider-calls.md#provider-pauses)) |
| `search()` | — | raises `NOT_SUPPORTED` | Search by name, ticker or ISIN |
| `fetch_asset_metadata()` | — | `None` | Asset type, currency, name, identifiers; never the profile |
| `cooldown_scope()` | — | `None` | The part of the provider a pause covers (the CSS Scraper: the page's host); `None` pauses the whole provider |
| `provider_help_url` | — | `None` | URL of the provider's documentation page |

!!! info "`supports_search` without a network call"

    `GET /assets/provider` reads `instance.supports_search`, which by default is `test_search_query is not None`: a
    local property, so listing the providers costs no cold-start HTTP call. A plugin may override it.

### 2️⃣ `AssetSourceManager`

The manager class in `assets/manager.py` composes the operation mixins:

- **Provider assignment**: link an asset to a provider (e.g. «AAPL» → `yfinance`).
- **Price sync**: the [three-phase pipeline](sync.md), behind `POST /assets/prices/sync`.
- **Price query**: the DB-only [bulk query](price-query.md) with backward fill, `POST /assets/prices/query`.
- **Current price**: the [live quotes](current-quotes.md) of `POST /assets/prices/current`, with database fallback.
  The Assets list and the asset page poll it for their
  [live prices](../../../frontend/components/features/live-ticker/polling.md#polling).
- **Event sync**: provider events stored in `asset_events`, keyed by `provider_assignment_id`, so manual events
  survive a sync.
- **Probe**: the dry-run provider test, `probe_provider_config()` ([Provider Probe](provider-calls.md#provider-probe)).

### 3️⃣ `AssetProviderRegistry`

Discovers the provider plugins with the [Registry Pattern](../../../architecture/patterns/registry_pattern.md).

### 4️⃣ `AssetEvent` Table

Stores the events of an asset, from providers or created by users. Events describe what happens to the **asset**
(DIVIDEND, INTEREST, SPLIT…); transactions describe what happens in a **portfolio** (BUY, SELL).

A sync replaces a provider's events by `(asset_id, date, type, provider_assignment_id)`. An event with
`provider_assignment_id = NULL` is a manual event, never replaced by a provider. Details: [Asset Events](../events/index.md).

## 🔗 Related Documentation

- 📊 [Assets & Pricing ER Diagram](../../../architecture/database/assets_pricing.md) — database schema
- 🔎 [Asset Search & Link-Finder](../search_link_finder.md) — the three-layer interactive search
- 📅 [Asset Events](../events/index.md) — event types, dedup strategy, auto-generation
- 🔌 [System Providers](../system_providers.md) — CSS Scraper, Scheduled Investment, all providers
- 📈 [Asset Plugin Guide](../../../architecture/patterns/asset_plugin_guide/index.md) — how to write a provider
