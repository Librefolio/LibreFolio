# 🔍 JustETF Provider (`justetf`)

The JustETF provider fetches ETF prices and metadata from [justetf.com](https://www.justetf.com/) with the
[`justetf-scraping`](https://github.com/Librefolio/justetf-scraping) library. An ETF's sector and geographic
distributions are its profile, read by the justETF enricher (see [Metadata](#metadata-fetch_asset_metadata)).

📖 **User Guide**: [JustETF — User Manual](../../../user/assets/providers/justetf.md)

---

## ⚙️ How it Works

1. **Identifier**: An ISIN code (e.g., `IE00B4L5Y983` for iShares Core MSCI World).
2. **Identifier Types**: Only `ISIN` is accepted.
3. **`provider_params`**: `{"currency": "EUR"|"USD"|"CHF"|"GBP"}` (default: EUR).

### 💱 Currency Architecture

The provider supports 4 currencies through JustETF's chart API (`load_chart(isin, currency)`); JustETF converts
server-side.

| Currency | Current Value | History | Notes |
|----------|:---:|:---:|---|
| EUR | ✅ | ✅ | gettex live quote, falling back to the daily `latestQuote`; chart |
| USD | ✅ | ✅ | Daily `latestQuote` only + chart (converted by JustETF) |
| CHF | ✅ | ✅ | Daily `latestQuote` only + chart (converted by JustETF) |
| GBP | ✅ | ✅ | Daily `latestQuote` only + chart (converted by JustETF) |

**Key distinction**: `fundCurrency` (from the overview API) is the NAV denomination, not the trading currency. A
USD-denominated fund (e.g., MSCI World) trades in EUR on European exchanges.

### 💰 Current Value (`get_current_value`)

1. **EUR — live gettex quote.** `_ensure_live_feed(isin)` starts (or reuses) the persistent feed, then the quote is
   read from `_live_quote_store`, else fetched once with `load_live_quote(isin)`. The date comes from the quote
   timestamp.

    The market-maker `mid` is preferred over `last`, which stays stuck at the opening-auction level all day on thinly
    traded ETFs.

2. **Any currency — daily fallback.** When no live price is found, and always for USD/CHF/GBP:
   `load_raw_chart(isin, currency)["latestQuote"]["raw"]`, dated `latestQuoteDate`. This is how USD, CHF and GBP get a
   current value.
3. Neither available → `NOT_FOUND`; any other exception → `FETCH_ERROR`.

### 📈 Historical Data (`get_history_value`)

- Uses `load_chart(isin, currency, add_current)` from justetf-scraping.
- `currency` read from `provider_params` (default EUR).
- `add_current=True` only if `end_date >= today` AND `currency == "EUR"` — gettex quotes are EUR-only.
- Returns `close` prices. Only today's EUR point (with `add_current`) is enriched with intraday open/high/low from `load_intraday_ohlc(isin)`, when the installed library provides it.
- Date range filtering is done in-memory after fetching the full chart.
- Cache key includes currency: `chart_{isin}_{currency}_{add_current}`.

### 🔎 Search (`search`)

- Searches against a **cached ETF list** (`load_overview()` DataFrame).
- Search is performed in-memory across: `name`, `ticker`, `wkn`, and ISIN (index).
- Case-insensitive string matching using pandas vectorized operations.
- **Multi-currency**: one result per ETF match in each of the 4 currencies (EUR/USD/CHF/GBP), with flag emojis; only
  in the user's `preferred_currency` when it is one of them.
- That setting is the user's own (`scope=user`, default `all`), read with `self.settings.get("preferred_currency")` in
  `search()` only: prices and history never depend on it
  ([Plugin Settings](../../architecture/patterns/plugin_settings/index.md#shipped-plugins)).
- Fund's native currency marked with 👑 (e.g., `"🇺🇸👑 iShares Core MSCI World"` for a USD-denominated fund); with a preferred currency, 👑 appears only on the funds denominated in it.
- All results have `identifier_type: ISIN` and `type: "ETF"`.

### 📋 Metadata (`fetch_asset_metadata`)

- Uses `get_etf_overview(isin, include_gettex=False)` for detailed profile data.
- Extracts:
    - **Currency**: from `provider_params["currency"]` (user's chosen price currency)
    - **Identifiers**: `identifier_isin` (input ISIN), `identifier_ticker` (if available)
- `asset_type` is always `ETF`.
- No description, countries or sectors: they are the asset's profile, which the justETF enricher reads
  (`backend/app/services/enricher_providers/justetf/`).

### 🔗 `get_asset_url`

Returns `https://www.justetf.com/en/etf-profile.html?isin={identifier}`.

### 📡 Live Quote Streaming

The JustETF provider maintains persistent **WebSocket connections** to the Gettex exchange for real-time price feeds:

- **`iterate_live_quote(isin)`** opens a WebSocket stream and yields price updates as they arrive.
- A background **daemon thread** per ISIN (`_live_quote_worker`) keeps the connection alive, reconnecting with
  exponential backoff (1 s, doubling, capped at 60 s).
- The worker does not retry forever: when the library raises `TimeoutError` (an ETF with no gettex quotes), the thread
  stops without reconnecting. `get_current_value()` treats a `TimeoutError` from `load_live_quote()` as «no live
  price» and falls through to the daily `latestQuote`.
- Prices are stored in a module-level `_live_quote_store` dictionary, each with the time it came (`_LiveQuote`).
- **A quote does not expire with age**: outside trade hours no update comes, and the last one is still the price.
- **A quote from before a sleep of the computer is read again** with `load_live_quote()`, and kept. The connection may
  have died with the sleep, and the feed notices only later. The sleep shows as the wall clock going further than the
  monotonic one, by more than `_SLEEP_GAP_SECONDS` (60 s).
- **`get_current_value()`** (EUR only): ensures the persistent feed first (`_ensure_live_feed`), then reads `_live_quote_store`, falling back to a one-shot `load_live_quote()`.
- **`shutdown_live_feeds()`** stops all daemon threads (called from the provider's `shutdown()` method at app teardown).

### 📅 Asset Events

During sync, the provider parses dividend data from `load_chart()` and generates **DIVIDEND events** via the standard event pipeline.

---

## ⚡ Caching Strategy

| Cache | Key | TTL | Max Size | Purpose |
|---|---|---|---|---|
| **ETF list** | `"etf_list"` | 1 hour | 100 | Avoid reloading the full overview DataFrame for each search |
| **Chart data** | `chart_{isin}_{currency}_{add_current}` | 1 hour | 500 | Cache historical chart per ISIN and currency |
| **Overview** | `overview_{isin}` | 1 hour | 500 | Cache ETF profile/metadata per ISIN |

All caches are global (module-level) TTL caches via `get_ttl_cache()`. They are populated lazily and cleared on server restart. Live gettex quotes are not TTL-cached: they sit in `_live_quote_store`, refreshed by the feed threads.

!!! info "No pre-warm of the ETF list"

    The `provider-prewarm` startup step (`_prewarm_provider_caches()` in
    `backend/app/services/platform/app_lifespan.py`) only instantiates each registered asset provider, and
    `JustETFProvider` does no work when constructed.

    The first `search()` loads the ETF list (`etf_list()` → `load_overview()`) and waits for the download; later
    searches read it from the cache until its 1-hour TTL expires.

---

## 🧪 Test Configuration

| Property | Value |
|---|---|
| `test_cases` | `[{identifier: "IE00B4L5Y983", identifier_type: ISIN, provider_params: {currency: "EUR"}}]` — EUR only, since the generic test expects a current value |
| `test_search_query` | `"iShares Core S&P 500"` |

---

## ⚠️ Limitations

- **ISIN only**: Does not accept tickers — use Yahoo Finance for ticker-based search.
- **Live price in EUR only**: the gettex feed is EUR; USD/CHF/GBP current values are the daily `latestQuote`, converted by justETF.
- **Scraping fragility**: The library scrapes justetf.com HTML. Site layout changes may break it.
- **Too many requests**: `justetf-scraping` has no error class of its own and reports an HTTP 429 only in its message
  («Got status 429…»). `raise_if_rate_limited()`, first in the handlers of current value, history, search and
  metadata, turns it into `AssetRateLimitedError`, so metadata does not answer `None` for it.
- No `Retry-After` reaches the plugin, so the pause is the core's own
  ([Provider Pauses](architecture/provider-calls.md#provider-pauses)).
- **Blocking I/O**: every justetf-scraping call is synchronous. The core runs the whole provider coroutine in a
  dedicated thread (`assets.core._run_provider_in_thread()`), so the event loop never waits on them. The live-quote,
  raw-chart and intraday reads also go through `asyncio.to_thread()`; `load_chart()`, `load_overview()` and
  `get_etf_overview()` are called directly.

---

## 📦 Dependency

- **Library**: [`justetf-scraping`](https://github.com/Librefolio/justetf-scraping) — installed from a git URL (ref `main`) declared in the `Pipfile`, not from PyPI.
- **Optional import**: If not installed, the provider raises `AssetSourceError("NOT_AVAILABLE")` on every call.
- **Transitive**: `pandas`, `requests`, `beautifulsoup4`.

---

## 🔗 Related Documentation

- 📖 [JustETF — User Guide](../../../user/assets/providers/justetf.md) — End-user configuration guide
- 📦 [Providers Overview](system_providers.md) — All available providers
- 💰 [Asset Architecture](architecture/index.md) — Sync pipeline and price queries
- 📈 [Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/index.md) — How to create a new provider


