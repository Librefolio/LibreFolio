# 📈 Yahoo Finance Provider (`yfinance`)

The Yahoo Finance provider fetches stock, ETF, crypto and index prices with the
[yfinance](https://github.com/ranaroussi/yfinance) library. It is the primary market data provider for LibreFolio.

**Implementation**: `backend/app/services/asset_source_providers/yahoo_finance/plugin.py`

📖 **User Guide**: [Yahoo Finance — User Manual](../../../user/assets/providers/yahoo-finance.md)

---

## ⚙️ How it Works

1. **Identifier**: a Yahoo Finance ticker symbol (e.g., `AAPL`, `BTC-USD`, `IE00B4L5Y983`).
2. **Identifier Types**: `TICKER` and `ISIN` are both accepted. yfinance resolves an ISIN internally.
3. **No `provider_params`**: Yahoo Finance needs no extra configuration.

### 💰 Current Value (`get_current_value`)

1. The asset-source service checks its **core current-value cache** (120 s TTL) before invoking the provider.
2. The provider calls `ticker.info`, the Yahoo `quoteSummary` endpoint: `regularMarketPrice`, `currency` and
   `regularMarketTime` in a **single lightweight call**.
3. When `regularMarketPrice` is null, the price falls back to `currentPrice` → `previousClose` →
   `regularMarketPreviousClose`. The mapping is `_quote_from_info()`, shared with the bulk read below.
4. `as_of_date` is the date of `regularMarketTime` in the exchange's timezone, `info["exchangeTimezoneName"]`, which
   `_exchange_zone()` turns into a `ZoneInfo`. It is UTC when Yahoo gives no zone or one the server does not know (see
   [Limitations](#limitations)), and the server's today without `regularMarketTime`.
5. **No `history()` call at all**: current value polling never touches the chart API.

!!! warning "Avoid `history()` and `fast_info` for current price"

    - `ticker.history()` calls the chart API and logs noisy `Entering history()` lines.
    - `ticker.fast_info` internally triggers **2 heavy HTTP calls** (`range=1y` + `range=5d`).
    - `ticker.info` uses the `quoteSummary` endpoint — lighter, returns price + currency together.

!!! tip "Cache TTL vs Polling Interval"

    The frontend polls every **30 s** for a responsive UI, while the core cache has a **120 s TTL**. Repeated polls
    for the same provider key can return without another Yahoo call.

### 📦 Current Values in Bulk (`get_current_values_bulk`) {: #bulk-current }

Yahoo reads the current values of many assets with **one** request: the v7 quote list,
`/v7/finance/quote?symbols=A,B,…`, up to 50 symbols per call (`bulk_current_max_items`). The core groups the assets
and calls it once per group ([Current Values Read in Bulk](architecture/current-quotes.md#bulk-current-reads)). So 20 Yahoo assets
cost one request per refresh interval instead of 20 `ticker.info` calls, each of which makes two requests
(`quoteSummary` and this same v7 quote).

- **Same answer as `get_current_value`.** Each v7 quote goes through `_quote_from_info()`: price, currency, and
  `regularMarketTime` read in `exchangeTimezoneName`. The v7 quote has no `currentPrice` or `previousClose`; its
  `regularMarketPreviousClose` closes the fallback chain.
- A test checks both paths on one recorded response, `backend/test_scripts/fixtures/yahoo/v7_quote_five_symbols.json`:
  a US stock, two ETFs in Milan and Xetra, two cryptos.
- **ISIN.** An ISIN item is first resolved to its symbol as `yf.Ticker(isin)` resolves it (one lookup per ISIN), then
  quoted in the same request.
- **Missing and wrong items.** A symbol Yahoo does not return gets no answer, and the core serves the last stored
  price. A quote without any price answers `NO_DATA`; an identifier type other than TICKER or ISIN answers
  `INVALID_IDENTIFIER_TYPE`. The other items are still answered.
- **Errors.** A «too many requests» refusal raises `AssetRateLimitedError` for the whole call, never retried, and the
  core pauses the provider. Any other failure of the request is `FETCH_ERROR`.

**Matched by symbol (a known limit).** The bulk read matches each v7 quote to its assets by the symbol Yahoo returns,
while `ticker.info` takes the first quote whatever its symbol. A ticker Yahoo answers under another symbol (an alias, a
renamed listing) is priced by `.info` but not by the bulk read: that asset is served its last stored price.

The symbol is logged once per process («Yahoo Finance returned no v7 quote for a symbol»). The fix is to assign the
symbol Yahoo uses.

**An internal of yfinance.** yfinance exposes no list read, so the plugin calls the helper `.info` uses inside,
`YfData().get_raw_json()`. `_bulk_quote_available()` checks at import that it is there. If a yfinance release moves it,
`supports_bulk_current` is `False` and the core reads one `ticker.info` per asset, with no other change.

**Checked against the real Yahoo** by `test_current_values_bulk` in the external suite
(`./dev.py test external asset-providers --providers yfinance`): one bulk call on the provider's test cases against the
single reads.

### 📈 Historical Data (`get_history_value`)

The public method delegates its local work to three helpers.

```mermaid
flowchart LR
    A[_acquire_history_data] --> M[_map_history_prices]
    A --> D[_parse_dividend_events]
    A --> S[_parse_split_events]
```

**1. Acquire — `_acquire_history_data()`**

- `start_date == "min"` calls `ticker.history(period="max", auto_adjust=False)`.
- A finite range calls `ticker.history(start=start_date, end=end_date + 1 day, auto_adjust=False)`, keeping
  LibreFolio's inclusive end date over yfinance's exclusive `end`.
- **The closes are the exchange's own** (`auto_adjust=False`): `Close` is not rewritten for the dividends paid since.
  yfinance's default rewrites it as of the day it is read, so rows saved on different days would carry different
  adjustments, and a return would count a dividend twice (in the price and in its event).
- Yahoo's `Close` stays adjusted for **splits** in either mode: AAPL's raw close of 28 Aug 2020, before its 4:1 of
  31 Aug 2020, is 124.81, not about 499 (see [Limitations](#limitations)). The splits come as events too; the extra `Adj Close` column
  of the raw frame is ignored.
- Dividend and split series are acquired independently and best-effort; one failing does not suppress the other or
  the prices.

**Currency.** The currency is Yahoo's own code (`ticker.info["currency"]`), `USD` when missing, passed on unchanged as
`FAHistoricalData.currency`. A London line quoted in pence gives `GBp`, whose price points and dividends carry `GBP`
(their schemas upper-case the code) with the numbers in pence.

Two guards in `test_yahoo_finance_errors.py` pin it: no validator may fold that field, and the plugin converts nothing.
Such an asset needs a quote base of 100, which the plugin suggests ([Quote Base Suggestion](#quote-base-suggestion)).

**2. Map — `_map_history_prices()`**

- Each row takes the calendar date of its own index value (`_normalize_yahoo_date()`). yfinance stamps a daily bar, a
  dividend and a split at midnight in the exchange's timezone (`scrapers/history.py`, `tz_localize(tz_exchange)`), so
  that date is the session's ([Dates on the Exchange's Own Day](architecture/sync.md#exchange-timezone)).
- Rows are filtered to the requested inclusive range.
- A row with `Close = NaN` is skipped. Optional `Open`, `High`, `Low` or `Volume` NaNs become `None`.
- The provider returns only actual trading days; the query layer performs backward fill.

**3. Events — `_parse_dividend_events()` and `_parse_split_events()`**

- Positive in-range dividends and non-trivial in-range split ratios become typed asset events, dated by
  `_normalize_yahoo_date()` as the prices.
- **A dividend of a minor-unit line is divided by the unit's factor.** Yahoo gives a London line's dividends in pence
  like its closes, so `1.9542` on a `GBp` line becomes `0.019542` GBP (`minor_unit_factor()`,
  `backend/app/utils/currency_units.py`).
- The prices keep their pence (the asset's quote base divides them), and a split ratio is a number of shares, never
  scaled.
- The two parsers are isolated best-effort, so either event family survives a failure in the other.

**Errors.** Validation and data failures are typed `AssetSourceError`s: `INVALID_IDENTIFIER_TYPE` for an unsupported
identifier type, `NOT_AVAILABLE` for a missing optional dependency, `NO_DATA` for an empty or unusable history,
`FETCH_ERROR` for a malformed or unexpected Yahoo response.

!!! info "No provider-internal thread hop"

    Yahoo's yfinance calls stay synchronous and direct: the provider does not call `asyncio.to_thread()`. The
    asset-source service runs the whole provider coroutine through `assets.core._run_provider_in_thread()`, in a
    dedicated thread with a new event loop.

### 🔎 Search (`search`)

- Uses `yfinance.Search(query)` for real-time ticker search; minimum query length **2 characters**; at most the **top
  20** quotes.
- `quoteType` is normalized to LibreFolio asset types: `equity → STOCK`, `etf → ETF`, `mutualfund → FUND`,
  `cryptocurrency → CRYPTO`, etc.
- A result whose currency is a minor unit carries a `quote_base_suggestion`: `GBp` gives
  `{"quantity": 100, "quote_currency": "GBp"}`; any other currency, or none, adds no key
  ([Quote Base Suggestion](#quote-base-suggestion)).

**Currency per result.** `_fetch_currency()` reads it from `fast_info`, cached for 24 hours. Only an answer is cached:
a currency, or Yahoo answering without one.

- A refusal for too many requests (`_is_rate_limited()`) raises `AssetRateLimitedError` at once, with no retry and
  nothing cached. The whole search leaves as rate limited at that result, the remaining currencies are not asked, and
  the core pauses Yahoo.
- Any other error gives that result no currency and is not cached: the next search asks again.

**A crypto's euro ticker.** On Yahoo a coin has one ticker per currency (`BTC-USD`, `BTC-EUR`), and the search answers
the dollar one only. `_with_euro_twins()` asks for the `-EUR` twin of every `CRYPTO` result ending in `-USD` whose twin
is not listed, all in **one** v7 quote-list request (`_fetch_v7_quotes`, the one of the bulk read).

A twin Yahoo quotes in `EUR` becomes a row right after its dollar row: `identifier` the twin, `currency` `EUR`, `type`
`CRYPTO`, `display_name` the quote's name.

- Nothing is asked when no twin is missing, or when the v7 helper is unavailable (`_bulk_quote_available()`).
- A transient error is retried by `_yf_with_retry` (up to 4.5 s of waits). If the request still fails, the search
  answers its dollar rows, with a warning.
- A refusal for too many requests leaves the whole search as rate limited, as on a result's currency, and the core
  pauses Yahoo.
- The twin rows come on top of the 20 results; the request is one more Yahoo request inside the one counted search
  call, like the currency reads.
- A twin Yahoo does not return, or returns in another currency, adds no row.

### 📋 Metadata (`fetch_asset_metadata`)

- Fetches the full `ticker.info` and extracts `asset_type`, `currency`, `identifier_ticker` and `identifier_isin`.
- The ISIN comes from `ticker.isin`, not available on every market.
- No description, countries or sectors, and no `Ticker.funds_data` for a fund: they are the asset's profile, which the
  Yahoo enricher reads (`backend/app/services/enricher_providers/yahoo_finance/`).
- **Error policy**: the ISIN is read apart, so a market without one costs only the ISIN and is logged; the metadata
  still comes back. Any other failure is logged as a warning and the method returns `None`. A «too many requests»
  refusal leaves as `AssetRateLimitedError`, like every other Yahoo call.

### 🔢 Quote Base Suggestion (`suggest_quote_base`) {: #quote-base-suggestion }

The prices of a London line quoted in pence (`GBp`) are stored in pence as `GBP` (see Historical Data above), so its
asset needs a quote base (`quote_base_quantity`, **Units per single price**) of 100. The plugin suggests it in two
places, both through `_quote_base_suggestion(currency)`:

- **Search**: from the currency each result already reads, as listed above.
- **`suggest_quote_base()`**: from the `fast_info` currency, through `_fetch_currency(identifier)` and its 24-hour
  cache, shared with the search. A `GBp` line gives `FAQuoteBaseSuggestion(quantity=100, quote_currency="GBp")`; any
  other currency, none, an empty identifier or a missing yfinance gives `None`.

The core asks `suggest_quote_base()` in the probe's `metadata` operation only, after `fetch_asset_metadata()` has
answered, with 5 s of its own
([Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/search.md#quote-base-suggestion)).

**The list of minor units.** `_quote_base_suggestion()` reads the factor from `minor_unit_factor()`, whose list is
`MINOR_UNIT_FACTORS` (`backend/app/utils/currency_units.py`). Codes are matched as reported, whitespace stripped, so
`GBP` or `gbp` get no suggestion.

Only `GBp`, 100, is listed. `ZAC` and `ILA`, the cents of Johannesburg and the agorot of Tel Aviv, are not ISO 4217
codes, and the schemas refuse them (`Currency.validate_code()` and `iso_currency_code()` in
`backend/app/schemas/common.py`). The portfolio data-quality report reads the same list
([Data Quality Banner](../../frontend/data-quality-banner/index.md)).

### 🔗 `get_asset_url`

Returns `https://finance.yahoo.com/quote/{identifier}`.

### 📅 Asset Events

During sync, the provider generates:

- **`DIVIDEND` events** from `ticker.dividends`: ex-dividend date and per-share amount.
- **`SPLIT` events** from `ticker.splits`: split date and ratio value (e.g., `4.0` for a 4:1 split).

Acquisition and parsing are best-effort and independent. The events returned are persisted by
`assets/event_store.py::_upsert_asset_events()`, keyed by `provider_assignment_id`, and dated on the exchange's day, as
the prices.

---

## ⚡ Caching Strategy

| Owner / Cache | Key | TTL | Max Size | Purpose |
|---|---|---|---|---|
| **Core current value** | Provider code + identifier + identifier type + provider-parameter hash + settings | 120 sec | 5000 | Avoid repeated Yahoo requests during current-price polling and refresh; filled by the [bulk read](#bulk-current) for every active Yahoo asset at once. |
| **Core history** | Provider code + identifier + identifier type + provider-parameter hash | 15 min | 500 | Reuse fetched date ranges during provider-driven refresh. |
| **Core search query** | Provider code + normalized query | 15 min | 500 | Avoid repeating the same provider search. |
| **Yahoo currency lookup** | `symbol` | 24 hours | 2000 | Cache the provider's `fast_info` currency sub-operation used by `search()` and `suggest_quote_base()`. Only answers are cached, never a refusal or an error. |

All are in-memory, per-process TTL caches created with `get_ttl_cache()`. The shared result caches are owned by
`assets/core.py`; Yahoo owns only its currency sub-operation cache.

!!! info "No provider-level history cache"

    The outer refresh layer may reuse its core history cache and persists fetched prices to the database.
    `get_prices_bulk()` is DB-only: it never calls Yahoo while serving a historical query (see
    [Architecture — Price Query](architecture/price-query.md#data-flow-price-query)).

---

## 🧪 Test Configuration

| Property | Value |
|---|---|
| `test_cases` | `AAPL`, `SWDA.MI`, `BTC-EUR` (all `TICKER`): a US stock, an ETF in Milan and a crypto in EUR, so the external bulk check reads three exchanges in one request |
| `test_search_query` | `"Apple"` |

---

## ⚠️ Limitations

- **Rate limits.** `_is_rate_limited()` recognises yfinance's `YFRateLimitError` and, in any error message, «429» as a
  whole word, «too many requests» or «rate limit». `_yf_with_retry()` then raises `AssetRateLimitedError` at once,
  without retrying in the thread; search and metadata let it through instead of answering `[]` or `None`.
- The core pauses the provider ([Provider Pauses](architecture/provider-calls.md#provider-pauses)); yfinance gives no `Retry-After`,
  so the pause is the core's own. A false positive costs a pause of about a minute. Other transient errors (timeouts,
  reset connections, `503`…) are retried: at most three attempts, 1.5 s and then 3 s apart.
- **ISIN resolution**: not every ISIN is resolvable by yfinance; it depends on market coverage.
- **Data gaps**: some tickers may have missing days or delayed data.
- **No timezone database** (Windows outside Docker without the PyPI `tzdata` package, a minimal container):
  `_exchange_zone()` gives None and the current value is dated in UTC. An Area/Location name (`Europe/Rome`) is logged
  as a warning once per name and process, *Exchange timezone unknown to this server's timezone database: the current
  value is dated in UTC*; a fixed offset or a name without an area is not.
- **Splits rewrite the past.** Yahoo's `Close` and `ticker.dividends` are both expressed in the share count *after
  every later split*, and `auto_adjust=False` does not undo it. AAPL's dividend of 7 Aug 2020 reads 0.205 (paid 0.82);
  NVDA's 2023 dividends read 0.004 (paid 0.04) after the 10:1 of June 2024.
- A position held before a split is therefore valued at its pre-split quantity times a post-split price, and a
  dividend event times the pre-split quantity comes out short. Yahoo offers no unadjusted close, so the plugin cannot
  fix it; the engine side is in [Price Resolver](../transactions/price_resolver.md#price-units-and-splits).

??? info "Data from an earlier version"

    - **Rows dated a day early.** Prices and events stored by version 1.2.1 or earlier carry the day before the
      session for exchanges east of UTC. They stay: a sync rewrites only the session days it fetches, and an event it
      fetches again is stored beside the old one ([Dates on the Exchange's Own Day](architecture/sync.md#exchange-timezone)).
    - **Rows adjusted for dividends.** History stored before closes were read with `auto_adjust=False` keeps the
      dividend adjustment of the day it was fetched; the scheduler re-reads only the last 14 days. A full Sync of the
      asset re-reads the whole history (its dialog warns before it overwrites).
    - **Pence dividends.** Dividends of a pence line stored before the minor-unit division stay in pence until that
      Sync.

---

## 📦 Dependency

- **Library**: [`yfinance`](https://pypi.org/project/yfinance/), installed with `pipenv install yfinance`.
- **Optional import**: without `yfinance`, current/history/search calls raise an `AssetSourceError` with error code
  `NOT_AVAILABLE`; metadata refresh degrades to `None`.
- **Transitive**: `pandas` (required by yfinance).

---

## 🔗 Related Documentation

- 📖 [Yahoo Finance — User Guide](../../../user/assets/providers/yahoo-finance.md) — End-user configuration guide
- 📦 [Providers Overview](system_providers.md) — All available providers
- 💰 [Asset Architecture](architecture/index.md) — Sync pipeline and price queries
- 📈 [Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/index.md) — How to create a new provider
