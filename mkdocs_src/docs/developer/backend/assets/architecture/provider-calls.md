# 🔌 Provider Calls

Every call to an asset provider goes through one boundary, `call_provider(provider, fn, *, timeout, scope=None)` in
`core.py`: live price, sync (history and today's quote), the bulk current read, search (streaming too), `resolve_url`
and the probe (its metadata operation included), the [scheduler](../../scheduler/index.md)'s calls included.

The boundary, in order:

1. refuses a provider that is not configured, with `NOT_CONFIGURED`
   ([Plugin Settings](../../../architecture/patterns/plugin_settings/runtime.md#not-configured));
2. refuses a paused provider, with `RATE_LIMITED` ([below](#provider-pauses));
3. counts the call against the instance call limit;
4. runs the call in a thread of its own (`_run_provider_in_thread()`), the provider's secrets masked in every line logged
   meanwhile and in the error it raises; an error whose text still shows a secret becomes `PROVIDER_ERROR`, and a call
   carrying a personal secret hides such a text whole
   ([Plugin Settings](../../../architecture/patterns/plugin_settings/index.md)).

The helpers beside it in `core.py`:

- `configured_provider(code, user_id=…)`: a new provider instance with its
  [plugin settings](../../../architecture/patterns/plugin_settings/index.md) bound, the user's personal ones included;
- `public_asset_url()`: withholds an asset URL that shows one of the provider's secrets;
- `cooldown_scope_for()`: the part of a provider a pause covers, from the plugin's `cooldown_scope()` hook;
- `settings_cache_part()` and `settings_cache_part_for()`: the part of a cache key that depends on the settings;
- `asset_cache_key()` and `drop_asset_cache_entries()`: the key of the history and current caches, and the drop of both
  entries of an assignment ([Caches](#cache-performance)).

## ⏸️ Provider Pauses After «Too Many Requests» {: #provider-pauses }

The boundary consults the process-wide pause registry, `backend/app/services/platform/provider_cooldown.py`.

```mermaid
flowchart LR
    O["Open"] -- "refusal" --> P["Paused"]
    P -- "pause ends" --> E["Expired"]
    E -- "one caller" --> T["Trial"]
    T -- "answer" --> O
    T -- "refusal: longer pause" --> P
    T -- "other error, timeout" --> E
```

- **A paused provider is not called.** The caller gets `AssetRateLimitedError` at once (`error_code="RATE_LIMITED"`,
  `retry_after` the seconds left), with no thread and no I/O.
- **A refusal pauses it.** When the plugin raises `AssetRateLimitedError`
  ([Asset Plugin Guide](../../../architecture/patterns/asset_plugin_guide/calls.md#too-many-requests)), the pause is
  60 s, then 120 s, 240 s… at each refusal in a row, up to 1 h, plus 0–10 % of jitter. A provider's `Retry-After` is
  honoured up to 24 h. The error goes on with `retry_after` the pause decided.
- **An answer ends a pause.** When a pause expires, one trial call goes through; the other callers keep getting
  `RATE_LIMITED` until its verdict. Another error or a timeout lets the next caller try.
- **Scope.** Callers with an identifier (live price, sync, bulk current read, probe) pass
  `scope=core.cooldown_scope_for(provider, identifier, identifier_type, provider_params)`: a refusal from a site the CSS
  Scraper reads pauses that host only. Search and `resolve_url` pass none: the whole provider is paused.
- **Caches first.** The caches are read before the boundary, so a cached value is still served during a pause.
- A test double that is not a plugin (no `PluginSettingsMixin`) has no settings and no pause: it is called as it is.

!!! example "Three refusals in a row"

    A provider refuses at 10:00: paused about 60 s. The trial at 10:01 is refused: about 120 s. The next trial at
    10:03 is refused again: about 240 s. The trial at 10:07 answers, and the pause ends.

### 🧮 The instance call limit

A provider with `calls_external_service` is counted before the call leaves, after the two refusals above, whatever the
call then meets: on its own row of `plugin_call_counters`, or on the shared group whose credits it spends
(`call_owner()`, `services/platform/call_counter.py`).

- **A full limit refuses without calling**: `AssetCallLimitError`, a `RATE_LIMITED` refusal whose `details` name the
  window and the limit, so every path answers it as a source's refusal.
- **The pause lasts exactly until the window ends** (at most 24 h; no base, no doubling), on a key of its own that
  carries the settings fingerprint (`provider_cooldown.record_limit_pause`, `Cooldowns.hold`). It never feeds the streak
  of a source's refusals, and a changed limit (a new fingerprint) is not held by the old pause, in every process. A source's
  pause is never lifted by a settings change.
- A count that ends with neither answer nor refusal (a cancellation) lets the next caller try.
- The counter waits at most 2 s for another writer's lock, then lets the call go uncounted. No caller holds a write
  transaction open while it calls a provider (guard: `services rate-limit-results`).

### ⚙️ Settings and results

Each process keeps its own pauses, in memory, on by default. Two variables tune them,
`LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` and `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` (admin guide:
[Provider Pauses](../../../../admin/settings/index.md); `.env.example`, section «Sleep and Wake»). With the pauses off, nothing
is skipped, and a refusal still reaches the caller as `RATE_LIMITED`, with the provider's own `Retry-After` or none. The
FX boundary, `call_fx_provider()`, does the same for rate providers
([Paused Providers](../../fx/configuration/paused-providers.md#paused-providers)).

What a caller returns while a provider is paused, or after it refused:

| Path | Result |
|---|---|
| Live price, `POST /assets/prices/current` (`FACurrentPriceItem`) | The last stored price, `source="db:last_known"`, HTTP 200, with `error_code="RATE_LIMITED"` and `retry_after`; with no stored price, `error` and the same two fields. The [live prices](../../../frontend/components/features/live-ticker.md) show that price, with no new text |
| Sync, `POST /assets/prices/sync` (`FARefreshResult`) | `error_code="RATE_LIMITED"` and `retry_after` on every item whose history or today's quote was refused: `failed` when nothing came back, `partial` or `ok` when the other call brought prices, which are saved. With two refusals, the longer wait |
| Probe, `POST /assets/provider/probe` | The operation fails with `error_code="RATE_LIMITED"`, `retry_after` on the result and in `error_details`: **Test Configuration** shows a ⚠️ with the time the pause ends |
| Search | The standard endpoint lists the provider in `providers_with_errors`; the stream's `provider_error` event adds `error_code` and `retry_after`. In the link-finder fallback a refused `resolve_url` only skips its URL |

## 🧪 Provider Probe

`POST /assets/provider/probe` tests a provider configuration as a **dry run**: nothing is persisted.

| Operation | What it tests |
|---|---|
| `current_price` | Fetches the latest price: the provider reaches the asset |
| `history` | Fetches the last 7 days: historical data is available |
| `metadata` | Fetches the asset metadata: the identifier resolves |

Each operation returns `success`, `execution_time_ms` and its own data.

- **`metadata`** also carries `quote_base_suggestion`, beside `patch_data` and never inside it: the plugin's
  [quote base suggestion](../../../architecture/patterns/asset_plugin_guide/search.md#quote-base-suggestion), asked once
  `fetch_asset_metadata()` has answered (with 5 s of its own), `null` when there is none.
- **`provider_url`** is the plugin's `get_asset_url()`, withheld (`null`) when it shows one of the provider's secrets:
  `core.public_asset_url()` drops it and logs a warning naming the provider
  ([Secrets](../../../architecture/patterns/plugin_settings/secrets.md#secrets)).

### 🚦 The per-user limit

Any user may start a probe, so each user gets at most 30 probes a minute (a `SlidingWindowLimiter` in
`api/v1/assets/providers.py`, counted per process). Past it the route answers 429
`{"error_code": "PROBE_RATE_LIMITED", "retry_after", "message"}` with `Retry-After`, before the provider is called.
The enricher calls (recognize, test, search, profile ask) share the same count.

- `LIBREFOLIO_PROBE_RATE_LIMIT` (`probe_rate_limit()` in `config/plugins.py`) sets the number, read at each probe by
  `probe_limiter()`: a change applies at the next probe, without a restart. `PROBES_BY_LIMIT` keeps one limiter per
  value, so a value it comes back to finds its counts.
- `0` turns the limit off, with a warning; a value that is not a whole number up to 10,000 is logged as an error and
  leaves 30. Each is logged once per value, and once at startup.
- `dev.py server --test` sets it to `0`: the E2E suites pick search results as one user, two probes a pick.

The web app says the refusal in the user's language, with the local time the wait ends, rounded up to the minute
(`probeRateLimitMessage()` in `features/assets/resolveProviderError.ts`): **Test Configuration** shows it as the result
row's detail and summary, **Ask Provider** as its error toast.

### 🖥️ In the web app

- **Test Configuration**, in the provider assignment section, runs `current_price` + `history`; the same test runs by
  itself right after a search result is picked. `NO_DATA`, `NOT_IMPLEMENTED` and `RATE_LIMITED` count as soft failures (a ⚠️
  that still passes the test).
- **Ask Provider**, in the asset modal, and the comparison after a search selection run `metadata` alone and diff its
  `patch_data` against the form in the browser: nothing is written until the asset is saved.

`resolveProviderError.ts` writes a failure in the user's language when `providerErrors.<CODE>` exists, and keeps the
backend's English message otherwise. Among the codes it knows:

- `NOT_CONFIGURED`, a required setting without a value, stays a failure (❌): *This provider must be configured before
  use* (`providerErrors.NOT_CONFIGURED`). **Configure**, next to the provider select, opens the provider's settings.
- `PROVIDER_ERROR`, an error the boundary replaced because it showed a secret: *The provider failed: {detail}* (`providerErrors.PROVIDER_ERROR`),
  `{detail}` being the masked description in `error_details.detail` (`<type>: ***` when the call carried a personal
  secret).
- `RATE_LIMITED`: «Paused for too many requests until {time}», `{time}` the end of the pause in local time, rounded up
  to the minute. The time alone when it ends today (`providerErrors.RATE_LIMITED`); the date and time otherwise
  (`providerErrors.RATE_LIMITED_DAY`, its own key because Italian, French and Spanish need another article before a
  date). With no known wait: «Too many requests: try again later» (`providerErrors.RATE_LIMITED_NO_TIME`).

Each text must fit the 60 characters of the result's one-line summary: `summarizeProbeError()` (`providerProbe.ts`)
cuts a longer one. Both files are in `frontend/src/lib/features/assets/`.

## 🔎 Interactive Search Stack {: #interactive-search }

`GET /assets/provider/search` and `GET /assets/provider/search/stream` use three layers:

1. **On-site search**: `provider.search(query)` runs first.
2. **`web_link_finder`**: only when on-site search returns nothing, the provider declares `resolvable_url_domains`, and
   the finder is enabled. It uses the `ddgs` library by default to find candidate URLs on the provider's domain.
3. **`resolve_url`**: each candidate becomes one search-item dict, a list, or `None`. Lists are flattened and
   de-duplicated by `(identifier, language)`.

An identifier post-filter keeps only resolved items whose identifier matches a known hint or query term, when such a
match exists: a broad external result set narrows to the exact ISIN of a broker report. Details:
[Asset Search & Link-Finder](../search_link_finder.md).

Both endpoints search for the signed-in user: each provider is a `configured_provider(code, user_id=…)`, with that user's
[personal settings](../../../architecture/patterns/plugin_settings/declaring.md#scopes) (such as justETF's preferred
currency), and the query cache key carries their fingerprint. A provider that does not answer is reported with its
reason:

| Reason | Standard search (`FAProviderSearchResponse`) | Stream (`provider_error` event) |
|---|---|---|
| Not configured: a required setting has no value | In `providers_with_errors` and `providers_not_configured`; logged at info level | `error_code: "NOT_CONFIGURED"`; logged at info level |
| Paused after «too many requests» | In `providers_with_errors` | `error_code: "RATE_LIMITED"` and `retry_after` |
| Another `AssetSourceError` | In `providers_with_errors` | The provider's own `error_code`, such as `SEARCH_ERROR` |
| Any other error | In `providers_with_errors` | No `error_code` |

A provider without search (`supports_search` false) is left out of both, not reported. The search box shows a row with
**Configure** for each provider not configured, whichever endpoint answered
([The Interface](../../../architecture/patterns/plugin_settings/interface.md#interface)).

!!! warning "Interactive only"

    The link-finder and `resolve_url` run only during interactive search. Sync, current-price and history fetches never
    call an external search: they use stored identifiers and `provider_params` only.

## ⚡ Cache & Performance

`assets/core.py` owns the five caches. The other modules reach them through `core`, so each has one identity and one
monkeypatch point.

| Cache | Size | Lifetime |
|---|---|---|
| `_asset_history_cache` | 500 | 15 min |
| `_asset_current_cache` | 5,000 | 2 min, or the provider's `current_min_refresh_seconds` |
| `_asset_metadata_cache` | 200 | 30 min |
| `_search_result_cache` | 5,000 | 24 h (single items) |
| `_search_query_cache` | 500 | 15 min (query → results) |

- **The current cache** holds 5,000 entries because a [bulk read](current-quotes.md#bulk-current-reads) caches every
  active asset of its provider. It holds a quote only once `storable_current_value()` has passed it, truncated if need
  be, so it never holds one that cannot be served or written.
- **Keys.** The live path and the sync share one key, `asset_cache_key()`: provider code, identifier, identifier type,
  the provider-parameter hash and the settings fingerprint. So a parameter change cannot reuse stale data, two assets
  with different parameters never share a value, and different settings never share an entry
  ([Plugin Settings](../../../architecture/patterns/plugin_settings/runtime.md#caching)). The history, metadata and
  search-query keys carry the fingerprint too.
- **Drops.** When a parametric assignment or an asset's currency changes, `drop_asset_cache_entries()` drops the
  entries, keyed the same way.
- **Pre-warm.** `_prewarm_provider_caches()` runs asynchronously in the application lifespan: it instantiates the
  registered providers, so those with internal data caches warm them.
- **Listing providers** reads `supports_search` locally, with no cold-start HTTP call on `GET /assets/provider`.
- **Bulk history reads**: `get_prices_bulk()` loads the in-range prices in one query, then does seed, event, FX and
  signal work from the database only.
