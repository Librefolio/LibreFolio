# 🧹 Cache Registry & Admin Endpoints

Backend services cache provider responses and computed aggregates in **named TTL caches** built on
[theine](https://github.com/Yiling-J/theine) (Rust-backed core). A small registry in
`backend/app/utils/runtime/cache.py` tracks every cache by name, and three endpoints under `/api/v1/settings/cache/*`
expose that registry to the UI. The rest of the settings system is described in [Settings System](settings/index.md).

```mermaid
flowchart LR
    SVC["service module"] -->|"get_ttl_cache(name, …)"| REG["_cache_registry"]
    REG --> API["/api/v1/settings/cache/*"]
    API --> UI["CachePanel.svelte"]
```

---

## 🧱 The named-cache registry

Services obtain a cache through the registry, never by constructing one ad hoc:

```python
from backend.app.utils.runtime.cache import get_ttl_cache

_fx_fetch_cache = get_ttl_cache("fx_provider_responses", maxsize=200, ttl=300)
```

`get_ttl_cache(name, maxsize, ttl)` returns a process-global `NamedCache`: a thin wrapper around `theine.Cache` that
binds a default TTL and exposes metadata for the admin views.

- `cache.set(key, value)` (a per-item `ttl=` overrides the default), `value, ok = cache.get(key)`,
  `cache.delete(key)`, `cache.clear()`, `len(cache)`;
- `cache.maxsize` and `cache.ttl` for the stats.

**Why theine:** W-TinyLFU eviction (adaptive LRU/LFU) when `maxsize` is reached; per-item TTL on write, with expiry
handled by a hierarchical timer wheel (no scanning); thread-safe by default, free-threaded Python 3.13.6+ included.

**A TTL counts the time asleep.** theine reads the monotonic clock, which on Linux stops while a laptop, a NAS or a
virtual machine is suspended: alone, it would serve last night's price in the morning. `NamedCache` therefore stores the
wall-clock instant each entry expires at beside its value, and `get()` treats an entry past it as absent. Whichever clock
gets there first ends the entry, so a wall clock set back never makes it last longer than its TTL awake. `len(cache)`
may still count an entry that expired asleep, until a new value or theine's own TTL replaces it.

!!! warning "`clear()` rebuilds the cache instance — by design"

    theine's own `clear()` empties the entry map but leaves the W-TinyLFU admission filter loaded with the frequencies
    of the dropped keys. Once a cache has filled up at least once, later `set()` calls are refused against those ghosts
    and the cache silently stops storing (measured on theine 2.0.0). `NamedCache.clear()` therefore swaps in a fresh
    `Cache` and closes the old one, so its timer-wheel thread does not leak. Never call `cache._cache.clear()`.

**Registry-level helpers:** `clear_cache(name)`, `clear_all_caches()`, `list_caches()` and `get_cache_stats(name)` for
the admin views, and `close_all_caches()`, called at application shutdown to stop the timer-wheel threads.

**Clears from the code.** The FX service calls `clear_cache(name)` itself, because its writes make cached portfolio
results stale. Every rate write — a provider sync that changed points, a manual upsert, a deletion that removed rows —
clears `portfolio_layer2` and `portfolio_blob` (see
[FX Architecture](../backend/fx/architecture/storage.md#portfolio-cache-invalidation)).

### 🗂️ The registered caches

Most caches register at import time; `yfinance_currency` registers only when its plugin instance is created. To
re-derive the list, grep `get_ttl_cache(` under `backend/app`.

| Cache | maxsize | TTL | Owner (`backend/app/services/`) |
|-------|--------:|----:|-------|
| `search_results` | 5000 | 24 h | `assets/core.py` — individual search items |
| `search_queries` | 500 | 15 min | `assets/core.py` — query → results |
| `asset_history_fetch` | 500 | 15 min | `assets/core.py` |
| `asset_current_fetch` | 5000 | 2 min, or the provider's `current_min_refresh_seconds` | `assets/core.py` |
| `fx_provider_responses` | 200 | 5 min | `fx/sync.py` |
| `fx_provider_currencies` | 32 | 24 h | `fx/catalog.py` — supported currencies per FX provider, for `GET /fx/providers` |
| `portfolio_blob` | 30 | 24 h | `financial_math/portfolio/engine.py` |
| `portfolio_layer2` | 20 | 30 min | `portfolio/report.py` |
| `portfolio_wac` | 200 | 1 h | `portfolio/wac.py` |
| `enricher_read` | 2000 | 1 h | `enrichers/refresh.py` |
| `upload_metadata` | 500 | 1 h | `files/static_uploads.py` |
| `justetf_overview` / `justetf_chart` | 500 | 1 h | justETF provider |
| `justetf_etf_list` | 100 | 1 h | justETF provider |
| `yfinance_currency` | 2000 | 24 h | Yahoo Finance provider |
| `scheduled_investment` | 256 | 48 h | scheduled-investment provider |
| `risk_optimization` / `risk_simulation` | 32 | 30 min | risk quant engines (`risk/quant/`) |

??? info "The FX currency lists after a failed fetch"

    When a provider's currency list cannot be fetched, `fx/catalog.py` stores a fallback in `fx_provider_currencies`
    with a short TTL: the last list that provider returned, for 5 min, or else the provider's built-in list (possibly
    empty), for 30 s. The last list each provider returned is kept in a module-level dict that no clear empties: after
    a clear, a fetch that fails still answers with that list.

### 🚫 Caches outside the registry

Two module-local caches stay outside the registry, so the admin panel does not list them:

- the image-preview cache (`PreviewCache` in `backend/app/api/v1/uploads.py`), sized by `PREVIEW_CACHE_MAX_MB`, 1 h TTL;
- the link-finder's 15-minute query cache in `backend/app/services/assets/web_link_finder.py`.

---

## 🌐 The three admin endpoints

Defined in `backend/app/api/v1/settings.py`; the schemas (`CacheStatusEntry`, `CacheStatusResponse`,
`CacheClearResponse`) live in `backend/app/schemas/settings.py`.

| Endpoint | Access | Behaviour |
|----------|--------|-----------|
| `GET /settings/cache/status` | **any authenticated user** | Lists every registered cache with `current_size`, `maxsize`, `ttl_seconds` |
| `POST /settings/cache/clear/{name}` | **admin only** (`require_admin`) | Clears one cache; `404` on an unknown name |
| `POST /settings/cache/clear-all` | **admin only** | Clears every registered cache; returns the count |

**Read for all, clear for admins.** Cache sizes are operational information useful to anyone («is the search cache
even populated?»). A clear forces provider re-fetches for the whole instance, so it stays behind the admin gate. Both
clears are audit-logged with the admin's id and username.

**Per process.** `_cache_registry` is a module-level dict: under `uvicorn --workers N`, a status read or a clear
reaches only the worker that served the request. A restart empties every worker's caches.

!!! warning "A clear is a slowdown, not a reset button"

    After a clear, the next fetch of the affected data hits the providers again: expect slowdowns comparable to a server
    restart. The UI says so in a danger-styled confirmation modal before either clear action.

---

## 🖥️ Frontend: `CachePanel.svelte`

`frontend/src/lib/features/settings/CachePanel.svelte` renders the registry as a table (name,
`current_size / maxsize`, human-formatted TTL) inside the **Settings → Administration → Global Settings** tab
(`GlobalSettingsTab.svelte`), which only administrators see.

- The panel loads its status whatever the lock.
- The per-row **Clear** buttons and **Clear all** are gated by the `canEdit` prop, which mirrors the Global Settings
  lock: destructive actions for unlocked admins only.

The status endpoint itself answers any authenticated user. See
[Settings components](../frontend/components/features/settings/index.md).

## 🧪 Tests

`backend/test_scripts/test_api/test_cache_admin_api.py` covers the contract:

- status readable by a normal user, `401` without a session;
- clears rejected for non-admins (`403`), a single clear on an unknown name `404`;
- a functional round-trip: it populates the `upload_metadata` cache through a real upload, clears it through the
  endpoint, and checks the size drop in a second status read.

The tests assert an **intersection** with a known-cache set, never the full registry, because some caches register
lazily.
