# 🔎 Asset Search & Link-Finder

LibreFolio resolves an interactive asset search through a **three-layer stack**. It turns whatever the user types — a
name, a ticker, an ISIN, or a whole line copied from a broker report — into a concrete, priceable asset candidate,
while automated price fetches stay completely free of any web search.

This page documents the **generic** machinery: the orchestration in `AssetSearchService`, the `web_link_finder`
module, the `resolve_url` capability, the `hints` mechanism and the identifier post-filter. Provider-specific
behaviour lives on each provider page: [Borsa Italiana](provider_borsa_italiana.md) is the only provider that opts into
layers 2 and 3.

---

## 📂 Where it lives

A small **standalone module** (the engine), **service-layer orchestration** and a thin **per-provider hook**:

| Piece | File | Role |
|-------|------|------|
| **`web_link_finder` module** | `backend/app/services/assets/web_link_finder.py` | Self-contained subsystem: the external-engine client (**ddgs** metasearch by default), config, TTL cache, domain filter. Knows nothing about providers or assets. |
| **Search orchestration** | `backend/app/services/assets/search.py` → `AssetSearchService` | Ties it together: `_augment_with_link_finder`, `_build_link_finder_queries`, `_filter_items_by_known_identifiers`, `_provider_url_for_item`. Decides *when* to fall back and *how* to narrow. |
| **Provider hook** | each provider's `resolve_url` / `resolvable_url_domains` | Turns a resolved URL back into search-item(s). Only Borsa Italiana implements it. |
| **Endpoints** | `backend/app/api/v1/assets/providers.py` | `/assets/provider/search[/stream]` accept the optional `hints` query param. |

```mermaid
graph LR
    EP["API /assets/provider/search[/stream]"] --> SVC

    subgraph SVC["assets/search.py — AssetSearchService (orchestration)"]
        A["_augment_with_link_finder"]
        B["_build_link_finder_queries"]
        C["_filter_items_by_known_identifiers"]
    end

    SVC -->|"query + domains"| WLF["web_link_finder.py<br/>(standalone engine module)"]
    WLF -->|"candidate URLs"| SVC
    SVC -->|"resolve_url(url)"| PROV["provider.resolve_url<br/>(e.g. Borsa Italiana)"]
    PROV -->|"search-item(s)"| SVC

    style WLF fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style PROV fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
```

---

## 🧱 The three layers

```mermaid
graph TD
    Q["User query<br/>(name / ticker / ISIN / report line)"] --> L1

    subgraph L1["Layer 1 — On-site search"]
        S1["provider.search(query)"]
    end

    L1 -->|"results"| OUT["Aggregated results"]
    L1 -->|"0 results"| L2

    subgraph L2["Layer 2 — web_link_finder (last resort)"]
        F1["find_candidate_urls(query, allowed_domains)"]
        F2["candidate provider-domain URLs"]
        F1 --> F2
    end

    L2 --> L3

    subgraph L3["Layer 3 — resolve_url"]
        R1["provider.resolve_url(url)"]
        R2["search-item dict or list<br/>{identifier, type,<br/>currency, provider_params}"]
        R1 --> R2
    end

    L3 -->|"non-None items"| OUT

    style S1 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style F1 fill:#fff3e0,color:#1b1b1b,stroke:#e65100
    style R1 fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
    style R2 fill:#e8f5e9,color:#1b1b1b,stroke:#2e7d32
```

| Layer | Where | When it runs | Purpose |
|-------|-------|--------------|---------|
| **L1 — on-site search** | `provider.search(query)` | Always | The provider's own search (e.g. `borsaitaliana.it` `cerca`, Yahoo, justETF). |
| **L2 — web link-finder** | `web_link_finder.find_candidate_urls()` | Only when L1 returns **0** items **and** the provider opts in **and** the finder is enabled | Uses an external **metasearch** engine (**ddgs** by default — bing / brave / google / DuckDuckGo / … aggregated) to find candidate **provider-domain** URLs for the query. |
| **L3 — URL resolver** | `provider.resolve_url(url)` | For each L2 candidate URL | Opens the page, extracts data, and returns one search-item dict, a list of search-item dicts, or `None` — the inverse of `get_asset_url`. |

!!! warning "Invariant — external search is interactive-only"

    Layers 2 and 3 are hit **only during interactive asset search**. Price fetches (frequent, automated) must
    **never** touch `web_link_finder`. An existing asset is priced by its stored identifier and `provider_params`
    (for Borsa Italiana funds, `provider_params.codice_fondo`), never by re-searching. Scheduled syncs stay
    deterministic and independent from external metasearch.

---

## 🎼 Orchestration (`AssetSearchService`)

Both `search()` (batch) and `search_stream()` (SSE) query every eligible provider in parallel. Each is a
`core.configured_provider(code, user_id=…)` carrying the searching user's
[personal settings](../../architecture/patterns/plugin_settings/declaring.md#scopes). Each `provider.search()` call
goes through `assets.core.call_provider()`, the boundary of every provider call, which runs it in
`_run_provider_in_thread()`.

```python
# backend/app/services/assets/search.py
async def search(query: str, provider_codes=None, hints: Optional[list[str]] = None, *, user_id: int | None = None) -> FAProviderSearchResponse
async def search_stream(query: str, provider_codes=None, hints: Optional[list[str]] = None, *, user_id: int | None = None) -> AsyncGenerator[str]
```

**`_augment_with_link_finder(code, provider, query, hints=None)`** runs when a provider returns 0 items **and**
`provider.supports_url_resolution` **and** `web_link_finder.is_enabled()`.

1. It builds the candidate queries (see [Hints](#hints-the-two-stage-stringone)) and calls `find_candidate_urls`.
2. It resolves each hit through `assets.core.call_provider()`, since `resolve_url` may do sync I/O.
3. It flattens one-item and list results, de-duplicates by `(identifier, language)`, and returns the non-`None`
   items, marked `via_web` for the UI («found via web»).

Any failure is caught and yields `[]`, so the search always completes and emits `done`. The augment path is
time-boxed and best-effort: an SSE search reaches its terminal `done` even when the external engine is slow or
blocked, and a provider with 0 results shows the No-Match state.

**`_provider_url_for_item(code, item)`** recomputes the `provider_url` display link from the item's `provider_params`
on every request, during serialization.

The stream sends one event per provider, then a last one:

| Event | Fields |
|-------|--------|
| `provider_results` | `provider_code`, `results` |
| `provider_error` | `provider_code`, `error` (the message), `error_code` for every `AssetSourceError` (`NOT_CONFIGURED`, `RATE_LIMITED`, or the provider's own code), `retry_after` with `RATE_LIMITED` |
| `done` | `total_results`, `providers_queried`, `providers_with_errors` |

The batch search lists every provider that failed in `providers_with_errors`, and those not called because a required
setting has no value also in `providers_not_configured`: see the reasons in
[Interactive Search Stack](architecture/provider-calls.md#interactive-search).

---

## 🌐 `web_link_finder` module

`backend/app/services/assets/web_link_finder.py` is a **LibreFolio-level** module, kept **out of** any scraping
library: the choice of external engine is a LibreFolio concern, not a provider's.

```python
async def find_candidate_urls(query: str, allowed_domains: list[str], *, max_results: int | None = None, path_hint: str | None = None) -> list[str]
def is_enabled() -> bool
```

- **Best-effort**: any failure (rate-limit, network error, missing optional dependency) yields `[]` and is never fatal.
- **`max_results`**: `None`, the default, takes `LIBREFOLIO_WEB_LINK_FINDER_MAX` (5 when unset).
- **Async-safe**: the engine's synchronous `search()` runs inside `asyncio.to_thread`; short timeout, small TTL cache,
  domain-filtered hits, structured logs.
- **Defensive import**: `ddgs` is imported behind a `_DDGS_OK` guard, so a missing dependency disables the module
  instead of breaking search.

**Pluggable engine** (`_build_engine()`, behind the synchronous `_SearchEngine` seam):

- The default `DdgsEngine` wraps the [`ddgs`](https://pypi.org/project/ddgs/) metasearch library, the maintained
  successor of `duckduckgo_search`. It aggregates ~10 upstream engines (bing / brave / google / duckduckgo /
  startpage / …) behind one `text(query, backend="auto")` call.
- `ApiKeyEngine` is the seam for a paid API (Brave / Bing / SerpAPI).
- The engine name `searxng` is accepted but has no adapter: `_build_engine()` logs it at debug level and uses `ddgs`.

### ⚙️ Configuration (env vars, all optional)

The variables are read in `backend/app/config/plugins.py`, from the process environment only: `web_link_finder.py`
calls its `web_link_finder_*()` accessors and reads no variable itself.

| Variable | Default | Meaning |
|----------|---------|---------|
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `1`/`0` master switch. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` \| `apikey` (`searxng` falls back to `ddgs`). |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | `""` | Key for the `apikey` engine (engine self-disables if absent). |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | `""` | Path of a file holding the API key instead: the key is a secret, read by `env_secret()` ([Secrets from Files](../../architecture/security/secrets.md#secrets-from-files)), so a blank value counts as unset. Read only when the `apikey` engine is built: a file that cannot give the key makes `_build_engine()` log `web_link_finder: <error>; disabling` and return no engine, so the search returns `[]` and the server keeps running. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | ddgs region (e.g. `wt-wt` worldwide, `it-it`). The worldwide default avoids US bias so IT pages aren't down-ranked. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | ddgs backend(s): `auto` rotates/aggregates, or a comma list (e.g. `google,bing`). |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Per-request timeout, seconds, read as a `float`: at least 1. Unset, blank, not a number, not finite or below 1: the default. `ddgs` takes whole seconds, so a fraction is rounded up (`math.ceil`): `1.5` gives 2. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Max candidate URLs returned, read as an `int`: at least 1. Unset, blank, not a whole number or below 1: the default. |

### 🕰️ Why `ddgs` {: #transport-history-why-ddgs }

A single scraped engine is fragile. Under back-to-back backend queries, DuckDuckGo's HTML endpoint answers with an
**HTTP 202 "anomaly" page with zero results**, while the same query works in a browser. A 202 is a 2xx, so
`raise_for_status()` does not fire, and the empty page reads as "no hits".

`ddgs` rotates and aggregates several upstream engines, so it sidesteps any single engine's rate-limiting. It needs
**no extra infrastructure** (a pure pip dependency), and DuckDuckGo stays one of its backends.

---

## 🔁 `resolve_url` — the generic URL → search-item capability

Any provider can opt into turning a page URL back into search-item(s), the inverse of `get_asset_url`. It is defined
on the `AssetSourceProvider` base class:

| Member | Default | Description |
|--------|---------|-------------|
| `resolvable_url_domains: list[str]` | `[]` | Domains this provider can resolve. |
| `supports_url_resolution` | derived | `bool(resolvable_url_domains)`. |
| `async resolve_url(url) -> dict \| list[dict] \| None` | `None` | Open → extract → return search-item(s), or `None` when the URL is not a recognisable asset page for this provider. |

`resolve_url` is only an **alternative entry point** into search: it returns the **same shape `search` would** for
that instrument. When one page maps to several rows, such as one item **per language** (Italian + English, with flags)
like an on-site `cerca` hit, it returns them **all as a list**. The orchestration flattens the result and
**de-duplicates by `(identifier, language)`**.

Each item matches the search-item shape (`identifier`, `identifier_type`, `display_name`, `currency`, `type`,
`provider_params`), so the create-asset flow consumes it directly.

`resolve_url` is **best-effort**: parse and fetch errors return `None`, never raise. The one exception is a refusal for
too many requests, raised as `AssetRateLimitedError` so that the core pauses the provider
([Too Many Requests](../../architecture/patterns/asset_plugin_guide/calls.md#too-many-requests)). The link-finder then
skips that URL without reporting an error.

!!! note "Scope"

    Borsa Italiana implements it for two page families. A **fund detail page** (`/borsa/fondi/dettaglio/{code}.html`)
    resolves to the **IT + EN pair** (Italian first, with flags), each with the fund's `codice_fondo`, or to the row of
    the user's preferred language alone.

    A **stock, bond or ETF scheda page** (`…/scheda/{ISIN}[-{MIC}].html`) is priced by ISIN. The ISIN and the optional
    MIC come from the URL, the market platform from a search by ISIN, and the items carry no `codice_fondo`.

---

## 🧵 Hints — the two-stage "stringone"

When the caller holds extra identifiers and names, typically extracted from a broker report during import, it passes
them as **`hints`**. Hints do two things.

### 1️⃣ Two-stage candidate query

`_build_link_finder_queries(query, hints)` produces an ordered, de-duplicated candidate list:

1. **Rich string**: every hint plus the base query, concatenated (whitespace-collapsed, not truncated or reordered).
   Example: `"LU2178929613 EURIZON NEXT 2.0 DIVERSIFICATO 40 P"`.
2. **Base query**: the bare query, as a fallback.

`_augment_with_link_finder` tries them **in order** and returns the items of the **first candidate that resolves
anything**. The rich query narrows the external engine when the bare query is too ambiguous: a bare ISIN on a
site-restricted search often surfaces every sibling share class. If it is over-constrained and finds nothing, the base
query still runs. With no hints, the list is just `[base]`.

!!! danger "Hints never touch the on-site `cerca`"

    The stringone lives **only** in the link-finder stage. Fed to the provider's L1 on-site search, which is stricter,
    a concatenated blob would return 0, losing the on-site path where the name alone would have matched.

### 2️⃣ Identifier post-filter

Even with the rich query, the external engine can return sibling instruments, so resolved items are narrowed by
`_filter_items_by_known_identifiers(items, [*hints, query])`:

- If **any** resolved item's `identifier` matches a known term (case-insensitive), only the matching items are kept.
- If **nothing** matches, **all** items are returned, and the user chooses.

Free-text name hints are inert here, since a name never equals an ISIN or ticker: only real identifiers filter. So a
bare-ISIN search that surfaces 5 sibling funds ends with the single exact match.

### 📥 Where hints come from

| Source | Hints passed |
|--------|--------------|
| Import wizard (create-asset) | Extracted ISIN + symbol + **all** candidate report names (`_createNames`). |
| Manual asset search | The query itself doubles as an identifier hint via the `[*hints, query]` merge in the filter. |

---

## 🌐 API

Both search endpoints accept an optional, repeatable `hints` query parameter:

```text
GET /api/v1/assets/provider/search?q=LU2178929613&providers=borsa_italiana&hints=LU2178929613&hints=EURIZON+NEXT+2.0+DIVERSIFICATO+40+P
GET /api/v1/assets/provider/search/stream?q=...&hints=...&hints=...
```

`hints` is an optional nullable array in the generated client (`./dev.py api sync`). Without it, the link-finder runs
the single base query.

---

## 🖥️ Frontend wiring

| Component | Prop | Role |
|-----------|------|------|
| `AssetSearchAutocomplete.svelte` | `hints?: string[]` | Appended as repeated `&hints=` on the SSE fetch URL (deduped client-side). It also reads why a provider did not answer: `error_code: "NOT_CONFIGURED"` on the stream, `providers_not_configured` on the REST fallback, each giving the provider a row with **Configure**. |
| `AssetSearchAutocomplete.svelte` | `reportContext?: SearchReportContext` | What the caller's form already holds (currency, asset type, identifiers), added to the «Let us know» report below; `null` by default. |
| `AssetModal.svelte` | `searchHints?: string[]` | Forwarded to the autocomplete, with `searchReportContext` as its `reportContext`: the form's currency, type and the identifier rows that have a value. |
| `ImportWizardModal.svelte` | `searchHints` | Built from the extracted ISIN + symbol + all candidate report names. |

An asset created from a resolved result already carries its `provider_params`, so it is priceable immediately, with no
extra UI step.

### 📣 «Can't find it? Let us know» {: #report-row }

Once a search has finished, whatever its outcome, the dropdown shows a report row (`reportPlacement`): at its bottom,
or between the Premium and the community sections when they show. Never while a search runs.

- `buildSearchReport()` (`frontend/src/lib/features/assets/assetSearchReport.ts`) writes the English subject and body.
- `supportChannel()` and `reportHref()` (`frontend/src/lib/features/support/supportChannel.ts`, shared with the other
  reports) choose where it goes and build the link.

**The outcome of each provider** comes from the stream: `provider_results` (a count) or `provider_error` (its
`error_code`, never the `error` message). On the REST fallback it comes from `providers_queried`,
`providers_with_errors` and `providers_not_configured`. A provider still silent when the search ends is `no answer`.
The report leaves from the browser, never from the server.

**The channel.** `supportChannel(value, {githubFallback})` turns the instance's `support_url` (`GET
/api/v1/system/instance`, through `instanceConfig`) into a channel. It checks the value again, although the backend
validated it, so that only http(s) and `mailto:` with one address become a link:

- `mailto`: subject and CRLF body in the link.
- `page`: an address `new URL()` parses as http(s), with a host name and no user name or password. The page opens in a
  new tab with the report in its query as `title` and `body`, encoded as for a GitHub issue. The body also goes to the
  clipboard, with a toast either way.
- A `page` carries the parsed `url.href`, normalized and absolute, never the raw value: a spelling such as `https:host`
  would otherwise resolve, as an href, to a path on the instance itself.
- Anything else, user info included, counts as missing, like an unset value: `github` (a prefilled new issue) with
  `githubFallback`, `null` without it.

**The GitHub fallback only on a confirmed self-hosted instance.** `AssetSearchAutocomplete.svelte` passes
`githubFallback = selfHostedConfirmed()` (`frontend/src/lib/features/instance/profile.ts`: `loaded`, and `profile` is
`selfhosted`; see [Instance configuration](../../frontend/state/app-state/instance-config.md#instance-config)). A
public issue would publish the profile, the provider codes and the identifiers.

On a managed instance, or before `GET /api/v1/system/instance` answers on this page load, a missing address gives a
`null` channel: `reportPlacement` is `null`, and the dropdown has no report row. The `loaded` guard is needed because
`instanceConfig` holds `DEFAULT_INSTANCE_CONFIG`, which says `selfhosted`, until then. A valid address works in both
profiles.

---

## 🐞 Fragility & limits

- **External metasearch is keyless by default and best-effort**: L2 is a convenience, not a guarantee. Upstream engine
  failures, missing dependencies or timeouts degrade to `[]`.
- **L2/L3 only trigger on a 0-result L1**: a provider that returns *any* on-site result never reaches the external
  stack, by design.
- **Site-restricted ranking is fuzzy**: the identifier post-filter, not the engine, guarantees precision when a known
  identifier is available.
- For a paid, reliable engine, implement the `ApiKeyEngine` and set `…_ENGINE=apikey` + `…_API_KEY`.

---

## 🔗 Related Documentation

- 🏗️ [Asset Architecture](architecture/index.md) — Sync pipeline, caching, search endpoints
- 📈 [Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/index.md) — How to build a provider (incl. `resolve_url`)
- 🇮🇹 [Borsa Italiana Provider](provider_borsa_italiana.md) — The reference implementer of L2/L3
