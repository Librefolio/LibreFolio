# 🪪 Enricher Plugin Guide

How to create a new **enricher**: a plugin that reads an asset's descriptive **profile** (costs, countries, sectors,
coupons, legal form, issuer…) from one outside source.

**Base class**: `EnricherPlugin` (in `backend/app/services/enrichers/base.py`)
**Plugin folder**: `backend/app/services/enricher_providers/<name>/` — the code in `plugin.py`, beside an `__init__.py`
holding only its docstring (see [Plugin Folder and Translations](contract.md#plugin-folder))
**Registry**: `EnricherRegistry` (in `backend/app/services/enrichers/registry.py`)

An enricher is a family of its own, separate from the price providers of the
[Asset Plugin Guide](../asset_plugin_guide/index.md). A price provider answers «what is it worth today»; an enricher
answers «what is it»: the TER of a fund, the coupon of a bond, the sector of a share.

The two families may read the same site (justETF, Yahoo Finance, Borsa Italiana and CoinGecko exist in both), but they
are separate plugins, and neither imports the other. Where both read one account, what they share is in the core
([the CoinGecko case study](core.md#coingecko)).

!!! info "Import from the defining module"

    The package `backend/app/services/enrichers/` re-exports nothing: its `__init__.py` holds only a docstring.
    Import `EnricherPlugin`, `EnricherBinding`, `EnricherReadItem` and the other names from
    `backend.app.services.enrichers.base`, and `EnricherRegistry` from
    `backend.app.services.enrichers.registry`.

## 📚 In this guide

- 📋 **[The Contract](contract.md)** — class attributes, methods, the binding, registration, a full example, the
  folder, settings and tests
- 📖 **[Reading](reading.md)** — `read()` and its outcomes, the profile catalogue's value shapes, the API routes
- ⚙️ **[What the Core Does](core.md)** — the «Recognize» cascade, the reads, call limits, refusals, freshness, the
  changes panel, and the CoinGecko case study

---

## 🤖 Tip: Let an LLM scaffold the enricher

Paste this page and its three sub-pages into an LLM, together with the source's documentation or a sample page, and
use this prompt:

!!! tip "Suggested prompt"

    ```text
    Here is the LibreFolio Enricher Plugin specification: [paste the four pages]

    I want to add an enricher for [SOURCE_NAME]. It knows these assets: [ETFs / bonds / shares…],
    by this identifier: [ISIN / ticker / an internal code]. A page looks like this:
    [paste a sample response or describe the fields]

    Write a complete Python EnricherPlugin. Follow all conventions: @register_provider(EnricherRegistry),
    class attributes code, name, terms, accepted_identifier_types, voices (catalogue keys only, per asset
    type) and default_priority (EVERY AssetType, None written out for a type not covered); plain blocking
    methods recognize, read, page_url and test_cases (search when the source has one). read yields one
    EnricherReadItem per binding with its index; numbers as decimal strings, never floats; percentages as
    fractions; a voice the source does not give is absent, never None. «Not found» is an outcome, not an
    exception. A 429 is an ERROR item with error_code RATE_LIMITED and retry_after, and every binding
    after it is refused the same way without a call. The call queue and the pause between calls live
    inside the plugin, at module level, so two reads running at once are paced together. No import from
    another plugin.
    ```

    After scaffolding, save it as `enricher_providers/<name>/plugin.py`, beside an `__init__.py` holding only a
    docstring, restart, and check it with `./dev.py test services enricher-contracts` and
    `./dev.py test external enrichers`.

---

## 🔄 Flow

The core asks an enricher three things, at three moments:

```mermaid
graph TD
    subgraph P1["1 — Recognize (before or after the asset exists)"]
        R1["recognize(binding)<br/><small>one identifier at a time,<br/>strongest first</small>"]
        R2["EnricherRecognition<br/><small>found, name, page_url,<br/>other identifiers</small>"]
        R1 --> R2
    end

    subgraph P2["2 — Bind (the user)"]
        B1["asset_enrichers.config<br/><small>code → binding,<br/>key order = priority</small>"]
    end

    subgraph P3["3 — Read (weekly job, Refresh, Ask)"]
        D1["read(bindings, keys)<br/><small>one item per binding,<br/>paced by the plugin</small>"]
        D2["🔧 Core: catalogue filter<br/><small>normalize_value</small>"]
        D3["🔧 Core: merge voice by voice<br/><small>first enricher of the order wins</small>"]
        D4["asset_profile_updates"]
        D1 --> D2 --> D3 --> D4
    end

    R2 --> B1 --> D1

    style R1 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style R2 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style B1 fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style D1 fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style D2 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
    style D3 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
    style D4 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

| Step | What it is |
|---|---|
| **Recognize** | Whether the source knows one binding, and how it names it. Light, writes nothing. The core uses it in the «Recognize» cascade («Riconosci» in the code) and in the enrichers window's **Test the binding** ([What the Core Does](core.md#core)) |
| **Bind** | The user's. The bindings of an asset are a JSON object stored in `asset_enrichers.config`, enricher code → binding; the order of its keys is the priority (`backend/app/services/enrichers/bindings.py`) |
| **Read** | Gives the voices. The plugin reads a list of bindings and yields one outcome per binding as it goes; the core filters every value through the profile catalogue, merges the enrichers voice by voice and stores the result |

**Plugin responsibility**: reach the source, translate its fields into catalogue voices (codes, ISO countries, decimal
strings), pace its own calls, and say for each binding whether it was read, not found, or failed.

**Core responsibility**: when to read, the one-hour read cache, the call limits, the catalogue check, the merge and
the order, storage, the weekly schedule and its retry after a refusal.

---

## 📜 The Four Mandatory Rules {: #rules }

These four rules are the contract of the family. A plugin that breaks one is not accepted.

1. **The site is read inside the plugin.** The plugin reaches its source through its own library or HTTP client,
   called from `recognize`, `read` and `search`. No site, client or endpoint is declared for the core to call or to
   pace: the core only calls the plugin's methods. The URLs a plugin exposes (`page_url`, `icon`, `help_url`) are
   shown to the user, never fetched by the core.
2. **No imports between plugins.** An enricher never imports another plugin, of its own family or of another one —
   not even the price provider of the same site. `./dev.py test utils gate-plugin-layout` rejects such an import.
3. **Only generic helpers are shared.** A plugin may import the core and the generic helpers of the project:
    - `normalize_country_to_iso3` (`backend/app/utils/asset/geo.py`);
    - `validate_sector` and `normalize_sector` (`backend/app/utils/asset/sector.py`);
    - `rate_limited_from_exception` and `rate_limited_from_response` (`backend/app/services/assets/base.py`);
    - a calculation of `backend/app/services/financial_math/` (Borsa Italiana's `annual_coupon_rate`).

    A helper only this plugin uses sits beside `plugin.py` as `_*.py`. The one exception is code that knows a source
    and serves two plugins of **one account**: it lives in the core, never in one of the two
    ([CoinGecko](core.md#coingecko)).
4. **The call queue and the pause between calls live inside `read`.** The core never paces an enricher: it hands a
   list of bindings to `read` and takes the items as they come. The plugin waits between two calls to its source.
   Its queue must also cover **two requests arriving together** — for example a user's «Refresh» while the weekly
   read is running, each in its own worker thread.

!!! warning "Where the queue must live"

    The registry builds a **new instance for every call** (`get_plugin_instance()` in
    `backend/app/services/platform/provider_registry.py`), so a lock or a «last call» time kept on `self` is never
    shared between two reads. Keep the queue at module level: a `Pacer`, see the [example](contract.md#example).
    Such a lock covers one process: with several workers, each process paces its own calls.

    Use the core's `Pacer` (`backend/app/utils/runtime/pacing.py`): one instance at module level, with the interval
    this plugin picks, and `_PACER.wait()` right before each call to the site — in `recognize`, `read` and `search`
    alike. It counts with `SlidingWindowLimiter` and sleeps in the worker thread, never on the event loop.

    justETF (1 s), Yahoo Finance (0.5 s), Borsa Italiana (1 s), ESMA (1 s) and CoinGecko (1 s) all do so; Borsa
    Italiana's library also paces the requests inside one session.

---

## 🧵 Execution Boundary

Every method of an enricher is a **plain blocking call** (`def`, never `async def`). The core runs each one away from
the event loop, in a worker thread:

| Method | Run by |
|---|---|
| `recognize` | `asyncio.to_thread` in the cascade (`backend/app/services/enrichers/recognize.py`) and in `POST /assets/enrichers/{code}/test` |
| `read` | `asyncio.to_thread` in `read_bindings()` (`backend/app/services/enrichers/refresh.py`), one thread per enricher, all enrichers at once |
| `search` | `asyncio.to_thread` in `GET /assets/enrichers/{code}/search` |
| `page_url` | `asyncio.to_thread` in `page_urls()` (`backend/app/services/enrichers/pages.py`), at every `GET /assets`: one thread for all the bindings of the read ([The Page of a Binding](contract.md#page-url)) |

So call your library or HTTP client directly, and wait on your module's `Pacer` before each call: you are already in
a worker thread, so the wait never blocks the event loop. Never add `asyncio.to_thread()` inside the plugin.

---

## 🔌 Turning Enrichers Off {: #turning-off }

`LIBREFOLIO_ENRICHERS_ENABLED` (`enrichers_enabled()` in `backend/app/config/plugins.py`) lists the enrichers active on
the instance, by code, separated by commas.

- Unset or blank, every enricher is active. Set, only the listed ones exist for the instance — catalogue, recognize,
  reads and settings.
- An asset bound to one left out keeps its binding, which the reads skip.
- The variable is read at every call, with no restart. A new plugin therefore stays off on an instance that sets the
  variable until the administrator lists it.

---

## 🔗 Related Documentation

- [Registry Pattern Overview](../registry_pattern.md) — How the plugin system works
- [Plugin Settings](../plugin_settings/index.md) — Declared settings, `NOT_CONFIGURED`, call limits, test-only plugins
- [Asset Plugin Guide](../asset_plugin_guide/index.md) — The price providers, the other family that reads the same sites
- [Market Data Scheduler](../../../backend/scheduler/index.md) — The job loop the weekly profile read runs in
