# 📈 Asset Plugin Guide

How to create a new **Asset Source Provider**: a plugin that fetches prices from one data source, and optionally
searches it, reads an asset's metadata and resolves the source's page URLs.

**Base class**: `AssetSourceProvider` (defined in
`backend/app/services/assets/base.py`)
**Plugin folder**: `backend/app/services/asset_source_providers/<name>/` — the code in `plugin.py`, beside an `__init__.py` holding only its docstring (see [Plugin Folder and Translations](contract.md#plugin-folder))
**Registry**: `AssetProviderRegistry`

!!! info "Import from the defining module"

    Import `AssetSourceProvider` and `AssetSourceError` from `backend.app.services.assets.base`;
    the thread runner and shared caches live in `backend.app.services.assets.core`. No facade
    re-exports them: the `backend/app/services/assets/` package `__init__.py` holds only a
    docstring.

---

## 🤖 Tip: Let an LLM scaffold the provider

Paste this guide (this page and its three sub-pages) into an LLM with the data source's API documentation and use
this prompt:

!!! tip "Suggested prompt"

    ```text
    Here is the LibreFolio Asset Source Provider specification: [paste this page]

    I want to add a provider for [DATA_SOURCE_NAME]. Their API works like this:
    [brief description, or paste their API docs]

    Write a complete Python AssetSourceProvider implementation. Follow all conventions:
    @register_provider, FACurrentValue, FAHistoricalData, FAPricePoint, direct calls to
    synchronous provider clients (never an internal asyncio.to_thread), test_cases, and
    test_search_query if applicable. An API key or any other secret is a plugin setting
    (settings_fields, read with self.settings in the operations, never in __init__), never a
    provider_params field, and never in get_asset_url(), in cooldown_scope() or in a request
    whose host comes from the identifier or the provider_params. LibreFolio's service layer
    supplies thread isolation. On "too many requests" (HTTP 429), raise AssetRateLimitedError
    (raise_if_rate_limited as the first line of the except) and never retry or sleep: the core
    pauses the provider.
    ```

    After scaffolding, implement `get_current_value()` and `get_history_value()`, add test
    cases, then save it as `asset_source_providers/<name>/plugin.py`, beside an `__init__.py`
    holding only a docstring, and restart.

---

## 🔄 Flow

The system calls provider methods in three distinct phases:

```mermaid
graph TD
    subgraph P1["Phase 1 — Search"]
        S1["🔎 search(query)"]
        S2["list of<br/>{identifier, name,<br/>currency, type}"]
        S1 --> S2
    end

    subgraph P2["Phase 2 — Current Price"]
        C1["💰 get_current_value(<br/>identifier, type, params)"]
        C2["FACurrentValue<br/>(price, currency, date)"]
        C1 --> C2
    end

    subgraph P3["Phase 3 — Historical Data"]
        H1["📈 get_history_value(<br/>identifier, ..., start, end)"]
        H2["FAHistoricalData<br/>(prices[], currency)"]
        H3["🔧 Core fills gaps<br/>(weekends, holidays)"]
        H1 --> H2 --> H3
    end

    P1 ~~~ P2 ~~~ P3

    style S1 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style S2 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style C1 fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style C2 fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style H1 fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style H2 fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style H3 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

**Phase 1** is optional but **strongly recommended** — enables users to discover and link assets without knowing the
exact identifier. See [Asset Search](search.md).

**Phase 2** fetches the latest price for the dashboard or manual refresh.

**Phase 3** fetches historical OHLCV data. The plugin returns only actual trading days — core fills gaps (weekends,
holidays) with last known value.

| Who | Does |
|---|---|
| **Plugin** | Fetches raw price data from the external source. Returns only actual data points (trading days). |
| **Core** | Gap filling (weekends/holidays → `backward_filled=True`), caching, database storage, currency conversion. |

## 🧵 Provider Execution Boundary

Provider contracts are asynchronous, but the service layer treats provider implementations as an isolation boundary.
Every provider I/O operation is invoked through the canonical `assets.core._run_provider_in_thread()` helper. It
starts a dedicated worker thread, creates a new event loop in that thread, runs the provider coroutine to completion,
and enforces the caller's timeout.

Service code reaches it through `assets.core.call_provider()`, the one boundary of every provider call, on an instance
from `configured_provider()`. Before and during the call, the boundary:

- checks the provider's [settings](contract.md#settings);
- checks whether the provider is paused after «too many requests» ([Too Many Requests](calls.md#too-many-requests));
- keeps its secrets masked while the call runs;
- hides an error's texts whole when the call carries a personal secret ([Secrets](contract.md#secrets)).

```mermaid
flowchart LR
    S["Service code"] --> CP["call_provider()"]
    CP --> T["_run_provider_in_thread()"]
    T --> P["Provider method<br/>(own thread + loop)"]
```

Consequently, a provider that wraps a synchronous SDK or HTTP client should call that client **directly** inside its
`async def` method:

```python
async def get_current_value(self, identifier, identifier_type, provider_params):
    raw = self._sync_client.fetch(identifier)  # Direct blocking call in provider thread
    return FACurrentValue(...)
```

Do **not** add `asyncio.to_thread()` or `run_in_executor()` inside the provider. Nesting another thread boundary
obscures timeout/error behavior and is unnecessary. The manager operations, metadata refresh, current/history refresh,
search, and URL resolution already route provider I/O through `_run_provider_in_thread()`.

Async-native provider clients also work, because their coroutines run on the dedicated thread's event loop.

This rule applies to provider I/O only. Ordinary endpoints and service functions still must not perform blocking I/O
directly on the application's main event loop.

---

## 📚 In this guide

- 📋 **[Contract](contract.md)** — the ABC methods, a full implementation example, the plugin folder and its
  translations, settings and secrets.
- 🔎 **[Asset Search](search.md)** — how search works, the search order, the search endpoints, the probe and the
  quote base suggestion.
- 🚦 **[Calls: Bulk and Too Many Requests](calls.md)** — current values in bulk, and how a plugin reports «too many
  requests».

---

## 🔗 Related Documentation

- 🏗️ [Asset Architecture](../../../backend/assets/architecture/index.md) — Provider interface, caching, refresh logic
- 🔌 [Asset Providers](../../../backend/assets/system_providers.md) — All providers (Yahoo Finance, JustETF, CoinGecko, CSS Scraper, Scheduled Investment, Borsa Italiana), with a summary table
- 🔄 [Registry Pattern Overview](../registry_pattern.md) — How the plugin system works
- 🎛️ [Plugin Settings](../plugin_settings/index.md) — Declared settings, secrets and the provider call boundary
