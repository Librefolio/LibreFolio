# 🔌 Asset Providers (Developer)

This section provides the technical deep-dive for each asset pricing provider in LibreFolio. For the end-user perspective, see the [User Manual — Providers](../../../user/assets/providers/index.md).

## 📦 Providers at a Glance

| Provider | Code | Features | `get_asset_url` | `params_schema` | Identifier Types | Test Level |
|:---|:---|:---|:---:|:---:|:---|:---|
| [**Yahoo Finance**](provider_yahoo_finance.md) | `yfinance` | History, Search, Metadata, Current Value (bulk when the `yfinance` helper is available) | ✅ | — | TICKER, ISIN | Beta |
| [**JustETF**](provider_justetf.md) | `justetf` | History, Search, Metadata, Current Value | ✅ | ✅ | ISIN | Beta |
| [**Borsa Italiana**](provider_borsa_italiana.md) | `borsa_italiana` | History, Search, Metadata, Current Value, URL resolution | ✅ | ✅ | ISIN | Beta |
| [**CSS Scraper**](provider_cssscraper.md) | `css_scraper` | Current Value | ✅ | ✅ | URL | Beta |
| [**Scheduled Investment**](provider_scheduled_investment.md) | `scheduled_investment` | History (Calc), Current Value (Calc), Events | — | ✅ | AUTO_GENERATED | Beta |
| [**CoinGecko**](provider_coingecko.md) | `coingecko` | History, Search, Metadata, Current Value (bulk) | ✅ | ✅ | COINGECKO_ID | Beta |
| **Mock Provider** | `mockprov` | History, Search, Metadata, Current Value (bulk) | — | — | TICKER, AUTO_GENERATED | Alpha |
| **Mock Counted Provider** | `mockcount` | History, Current Value | — | — | TICKER, AUTO_GENERATED | Alpha |

### 🔑 Feature Key

- 📈 **History**: Can fetch historical OHLC data.
- 🔎 **Search**: Supports searching for assets by name/ticker. Detected via `test_search_query is not None`.
- 📋 **Metadata**: Can fetch asset details (type, currency, name, identifiers) via `fetch_asset_metadata()`; the description, sectors and countries are the enrichers' (plan 68, D6).
- 💰 **Current Value**: Can fetch the latest real-time price.
- 📊 **Events**: Can produce asset events, returned with the history in `FAHistoricalData.events` — dividends and splits (Yahoo Finance), dividends (JustETF), interest and settlements (Scheduled Investment). There is no `supports_events` flag.
- 🔗 **`get_asset_url`**: Generates a link to the provider's page for this asset (e.g., Yahoo Finance quote page).
- 🧩 **`params_schema`**: Exposes a form schema for the frontend to render dynamic configuration fields.
- 🧪 **Probe**: All providers support `POST /assets/provider/probe` for dry-run testing (`current_price`, `history`, `metadata` operations).

### 📝 Notes

- **CSS Scraper** `get_asset_url` returns the identifier itself (which is the URL to scrape).
- **Scheduled Investment** uses `AUTO_GENERATED` identifier type — no external identifier needed.
- **CoinGecko** uses `COINGECKO_ID`: its id (`bitcoin`) is CoinGecko's own code, no official identifier. The plugin
  receives it as `IdentifierType.OTHER`, as a `URL` is. Its search rows are typed `OTHER`. For a provider that accepts
  `COINGECKO_ID`, and for it only, choosing such a row gives the assignment `COINGECKO_ID` and adds `<provider>:<id>`
  (`coingecko:bitcoin`) to the asset's other identifiers, as its metadata does; the asset's ticker is the coin's
  symbol, from the metadata. Any other provider's `OTHER` row behaves as before: Borsa Italiana's fallback keeps the
  fund's bare code, and the server reads `OTHER` as `URL` (project 76).
- **Mock Counted Provider** (`mockcount`) is test-only too: a fixed 100.00 USD price, counted at the call boundary, for the tests of the call limits; no search, no metadata, no bulk read.
- **Mock Provider** (`mockprov`) is test-only: always registered, but served only when `LIBREFOLIO_TEST_MODE` is on; outside test mode its registry withholds it, and naming it reaches nothing ([Test-Only Plugins](../../architecture/patterns/plugin_settings/tests.md#test-only)).

---

## 📈 [Yahoo Finance (`yfinance`)](provider_yahoo_finance.md)

The primary market data provider — fetches stock, ETF, crypto, and index prices using the [yfinance](https://github.com/ranaroussi/yfinance) library.

- **Features**: History, Search, Metadata, Current Value
- **Identifier types**: `TICKER`, `ISIN`
- **Key details**: `ticker.info` for current price (no `history()` or `fast_info`), core search-query cache (15 min TTL), currency caching (24h), single-sector metadata (no geographic split)
- 📖 [Technical Details →](provider_yahoo_finance.md)
- 📖 [User Guide →](../../../user/assets/providers/yahoo-finance.md)

---

## 🔍 [JustETF (`justetf`)](provider_justetf.md)

Specialized ETF provider — fetches data from [justetf.com](https://www.justetf.com/) including sector and geographic distributions.

- **Features**: History, Search, Metadata, Current Value (gettex live in EUR, daily `latestQuote` otherwise)
- **Identifier types**: `ISIN`
- **Key details**: Cached ETF list for instant search, Gettex WebSocket for real-time quotes, geographic/sector distributions, ETF list loaded lazily and cached for 1 hour
- 📖 [Technical Details →](provider_justetf.md)
- 📖 [User Guide →](../../../user/assets/providers/justetf.md)

---

## 🇮🇹 [Borsa Italiana (`borsa_italiana`)](provider_borsa_italiana.md)

Italian market data provider — fetches stocks, bonds (BTP), and ETFs listed on Borsa Italiana using the [`borsa-italiana-scraping`](https://github.com/Librefolio/borsaItaliana-scraping) library.

- **Features**: History, Search, Metadata, Current Value
- **Identifier types**: `ISIN`
- **Provider params**: Optional `language` (`"en"` / `"it"`), `codice_fondo` for mutual funds, `mic` / `platform` for market routing; the page `url` is stored automatically
- **URL resolution**: `resolvable_url_domains = ["borsaitaliana.it"]`; `resolve_url(url)` returns the canonical IT + EN result set for fund/detail pages, then search flattens and de-dupes by `(identifier, language)`
- **Key details**: Full OHLCV history for listed instruments, dual-language search with flag emojis, fund NAV pricing by internal `codice_fondo` (not ISIN), current fund NAV only when NAV date is today, fund history as one NAV point at its real date, `identifier_other` stored as a JSON list for alternative technical identifiers
- 📖 [Technical Details →](provider_borsa_italiana.md)

---

## 🦎 [CoinGecko (`coingecko`)](provider_coingecko.md)

Cryptocurrency prices from CoinGecko through its official SDK (`coingecko-sdk` 5.1.0), on the account of the shared
group `coingecko` (an API key; the free Demo plan is enough).

- **Features**: Current Value (in bulk too), History (daily), Search, Metadata
- **Identifier type**: `COINGECKO_ID`, CoinGecko's own id (`bitcoin`), received as `IdentifierType.OTHER`
- **Provider params**: `vs_currency`, required, one of 45 national currencies; it must be the asset's currency
- **Key details**: the point at 00:00 UTC of day D is the close of D−1; the Demo plan answers the last 365 days, and the
  refresh says from which day; «Powered by CoinGecko» shown on its settings card and its manual page
- 📖 [Technical Details →](provider_coingecko.md)

---

## 🌐 [CSS Scraper (`css_scraper`)](provider_cssscraper.md)

A versatile provider that can extract a current price from **any public webpage** using a CSS selector. Useful for tracking assets from niche sources without an API.

- **Features**: Current Value only (no historical data)
- **Identifier type**: `URL`
- **Key config**: `current_css_selector`, `currency`, `decimal_format`
- 📖 [Technical Details →](provider_cssscraper.md)
- 📖 [User Guide →](../../../user/assets/providers/css-scraper.md)

---

## 📅 [Scheduled Investment (`scheduled_investment`)](provider_scheduled_investment.md)

A synthetic, deterministic provider that calculates asset value based on a predefined interest schedule. No external calls, no DB access — pure math.

- **Features**: Calculated History, Auto-generated Events (💵 INTEREST, 🏁 MATURITY_SETTLEMENT)
- **Identifier type**: `AUTO_GENERATED`
- **Key config**: `initial_value`, `schedule[]`, `day_count`, `interest_type`, `late_interest`
- 📖 [Technical Details →](provider_scheduled_investment.md)
- 📖 [User Guide →](../../../user/assets/providers/scheduled-investment.md)

---

## 🔗 Related Documentation

- 📅 [Asset Events](events.md) — Event types, dedup strategy, MATURITY_SETTLEMENT
- 📐 [Day Count Conventions](../../../financial-theory/fundamentals/day-count.md) — ACT/365, ACT/360, 30/360, ACT/ACT
- 📊 [Asset Types](../../../financial-theory/instruments/asset-types/index.md) — CROWDFUND, BOND, etc.
- 💰 [Asset Architecture](architecture.md) — Sync pipeline and event persistence
- 📈 [Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/index.md) — How to create a new provider
