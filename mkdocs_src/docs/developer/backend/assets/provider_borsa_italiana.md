# 🇮🇹 Borsa Italiana Provider (`borsa_italiana`)

The Borsa Italiana provider fetches financial data from [borsaitaliana.it](https://www.borsaitaliana.it/) with the
[`borsa-italiana-scraping`](https://github.com/Librefolio/borsaItaliana-scraping) library. It covers stocks, bonds
(BTP included) and ETFs on the Borsa Italiana markets (MTA, MOT, ETFPlus…), and the funds/SICAVs that have a Borsa
fund-detail page.

---

## ⚙️ How it Works

1. **Identifier**: an ISIN code (e.g., `IT0003128367` for ENEL S.p.A.) for listed instruments.
2. **Identifier Types**: `ISIN` for listed instruments. A mutual fund is priced by a Borsa **internal code** in
   `provider_params.codice_fondo` (see [Mutual funds](#mutual-funds-nav-by-internal-code)). Its identifier is the real
   ISIN when the fund page shows one, an `OTHER` identifier otherwise.
3. **`provider_params`**: `language`, `codice_fondo`, `mic` and `platform` are form fields (see
   [`params_schema`](#params_schema-dynamic-ui-form)), plus `url`.
    - `language` sets the language of asset names, metadata and the provider URL.
    - `codice_fondo`, when present, prices through the **fund NAV path** instead of the market API.
    - `mic` and `platform` come from the search result's own link and route the instrument page and metadata to the
      right market (see [Market routing](#market-routing-mic-platform)).
    - `url` is not a form field: it is set to the instrument's own page, the site's search `link` or the page
      `resolve_url` loaded (`scheda.url_pagina`). `get_asset_url` and metadata prefer it.

A stored `url` keeps a EuroTLX link working even when `platform` is missing, as happens for an asset created while the
site search had the ISIN de-indexed.

### 🧭 Market routing (mic / platform)

Borsa Italiana lists the same instrument families on several markets (MTA, MOT, ExtraMOT, ETFplus, SeDeX, MIV,
EuroTLX, GEM). Most resolve through the universal `search/scheda.html?code={ISIN}` URL, **but EuroTLX does not**: it
needs `mic=ETLX&platform=TLX`, or the URL stays on a dead generic page.

The provider takes `mic`/`platform` from the **site's own search `link`**, never from a hardcoded map, stores them in
`provider_params` and reuses them everywhere:

- **Search results** carry `provider_params: {language, mic, platform?, url}`, with `url` the site's own `link`. The
  URL and the pricing are correct *by construction* for any market.
- **Dead-result filter**: a non-fund result with no parseable `mic` in its link is **skipped**, so no result points to
  the unresolved `/search/` page. Indices (`Indice`/`Index`) are excluded: they are benchmarks, not purchasable
  instruments (`_TIPO_NON_ASSET`).
- **History auto-discovery** (in the library): the chart API knows only XMIL/ETLX. When an ISIN is unknown to XMIL and
  no exchange is passed, the library finds the MIC through the site search and retries, so an asset stored without
  `mic` still gets its history.
- **`UNSUPPORTED_PAGE`**: when even mic/platform cannot resolve a parseable market page (a family not handled yet), the
  provider raises `UNSUPPORTED_PAGE`, whose message invites the user to open a GitHub issue.

### 💱 Currency

A listed instrument is priced in its **trading** currency on Borsa Italiana: **EUR** for most listings, **USD** for
FX-denominated EuroTLX bonds such as the US Treasury `US912810TU25`. One source serves both sides: **the metadata
currency is the currency the prices carry**.

- **Prices** (`get_current_value`, `get_history_value`): the currency of the `grafici.borsaitaliana.it` chart-API reply
  (`ottieni_prezzo_corrente` / `ottieni_storico`), `EUR` when the reply carries none. History goes through
  `_storico_con_mic_retry`: the default route first, then, on `StrumentoNonTrovato`, the stored `mic` as the exchange.
- **Metadata and `resolve_url`** (listed instruments): the module helper `_price_api_currency(identifier, mic)` asks
  the chart API, with the same `_storico_con_mic_retry` call and the same `EUR` default. The currency is **not** read
  from the scheda page (see below).
- **Currency unknown**: when that call fails, `fetch_asset_metadata` leaves `currency` **unset** in the
  `FAAssetPatchItem`, so a metadata refresh keeps the stored currency (patch contract: absent → keep; present, even
  `None` → update). `resolve_url` rows carry `currency: None`.
- **Search**: rows for listed instruments carry `currency: None`, since the `cerca` payload has none; the metadata
  fetch fills it.
- **Funds** (`codice_fondo`): the currency comes from the fund page (`DatiFondo.valuta`, default `EUR`).

!!! info "Why not the scheda page's currency"

    ETF/ETC scheda pages often show only the fund's **denomination** currency («Valuta di Denominazione USD»), while the
    instrument trades, and is priced, in EUR. Read off the scheda, that gives USD metadata over EUR prices, as for
    Invesco Physical Gold ETC `IE00B579F325`, iShares Core MSCI World `IE00B4L5Y983` or iShares Core S&P 500
    `IE00B5BMR087`.

    The library's scheda parser matches «Valuta» / «Currency» only as an exact label and exposes the denomination
    apart, as `SchedaStrumento.valuta_denominazione`, which the plugin does not use. The chart-API source still
    matters for current prices: `ottieni_prezzo_corrente` falls back to scraping the scheda when its chart-API read
    fails.

### 💰 Current Value (`get_current_value`)

- **Funds** (`codice_fondo` set): the fund NAV, **only if the published NAV is dated today**. A NAV is published once a
  day with a lag, and a stale NAV shown as "current" would misstate the portfolio.
- When the NAV date is not today, the provider raises `NO_DATA` and stores no price for today. Valuation carries the
  latest observation forward through the unified price resolver (`backend/app/services/financial_math/price_marks.py`):
  the last NAV point, or a more recent trade-derived mark (`LAST_TRADE_PRICE`). There is no separate last-buy fallback.
- **Listed instruments**: `ottieni_prezzo_corrente(isin, mic=…, platform=…)`. On `StrumentoNonRisolto` /
  `StrumentoNonTrovato` with a stored `mic`, it retries once with `exchange=mic`: EuroTLX answers under its own
  exchange code, equal to the MIC.
- Returns `FACurrentValue` with price, date, currency and source (`"Borsa Italiana"`).

### 📈 Historical Data (`get_history_value`)

- **Funds** (`codice_fondo` set): the fund page shows only the **latest NAV**, no series, dated to the day it refers
  to. The provider returns a **single price point** on that date, or none when it is out of range; the core
  backward-fills the gaps.
- **Listed instruments**: `ottieni_storico(isin, periodo)` from the `grafici.borsaitaliana.it` JSON API.
    - Full **OHLCV data** (open, high, low, close, volume) for each trading day.
    - **Period selection** (`_select_period`): the API has fixed windows (`1M`, `3M`, `6M`, `1Y`, `3Y`, `5Y`, `MAX`);
      the provider picks the smallest that covers `start_date..end_date`.
    - Results are filtered in memory to the exact range. The plugin returns trading days only; the core fills
      weekends and holidays.

### 🧾 Mutual funds (NAV by internal code)

Mutual funds and SICAVs are **not** on the XMIL market API, so `ottieni_storico` / `ottieni_prezzo_corrente` cannot
price them. Their only public NAV source is the fund detail page `/borsa/fondi/dettaglio/{code}.html`, addressed by a
Borsa **internal code** (`2FADB…`) that is **not** the ISIN. The library exposes:

- `ottieni_dati_fondo(codice, sessione)` → `DatiFondo`: NAV, currency, NAV date (dd/mm/yy), name, and the real **ISIN
  read from the page**.
- `DatiFondo` also carries the page's descriptive sections, `caratteristiche`, `societa_gestione` and `costi`, each a
  `label → value` dict without `N.D.` placeholders. The provider does not read them: the Borsa Italiana enricher reads
  `caratteristiche` and `costi` for the fund's profile.
- `ottieni_dati_fondo_da_url(url, sessione)` / `estrai_codice_da_url(url)`: the URL variant `resolve_url` uses.

The provider stores the internal code in `provider_params.codice_fondo` when the asset is created (from search or
`resolve_url`). Pricing then uses that code with **no external search**: a price fetch never hits a web search, which
keeps automated syncs deterministic.

### 🔎 Search (`search`)

- Uses `cerca(query)`, the internal JSON search engine of borsaitaliana.it, across stocks, bonds, ETFs, ETC/ETN and
  funds.
- Fund names are indexed with Borsa abbreviations (`Obbligaz.` for `Obbligazionaria`), so the provider retries common
  full words with abbreviated variants (`_search_query_variants`).
- **Funds**: `cerca` returns the **internal code** in its `isin` field. The provider fetches each fund page **once per
  code** (in-search cache) through `ottieni_dati_fondo`, sets the real ISIN as the `identifier` and keeps the code in
  `provider_params.codice_fondo`. Without the page or its ISIN, the code becomes an `OTHER` identifier, still priced
  by NAV.

**Languages.** Each instrument gives two rows, 🇮🇹 Italiano and 🇬🇧 English, with the flag in `display_name`, or only
the row of the user's `preferred_language` (`it` or `en`; `all`, the default, keeps both). Each row carries
`provider_params: {language: "en"|"it"}`, so the choice is kept on assignment.

The preference is the user's own setting (`scope=user`), read in `_emitted_languages()`, shared by search and
`resolve_url`. It chooses the rows emitted, never the language `cerca` is called in: that is the first of
`_languages_in_order()`, Italian ([Plugin Settings](../../architecture/patterns/plugin_settings/index.md#shipped-plugins)).

**Ordering.** Results are **grouped by the `cerca` identifier** (the internal code for funds, the real ISIN otherwise)
in first-seen order, Italian before English inside each group. Sibling funds, whose internal codes may differ by one
letter, do not interleave across languages. Grouping also de-duplicates per `(identifier, language)`.

**Last-resort external fallback.** When `cerca` returns nothing, the search orchestration calls the
[`web_link_finder`](search_link_finder.md) stack to turn the query into a candidate Borsa page URL, then
`resolve_url`s it. Caller `hints` (an ISIN and names from a report) drive a two-stage query and an identifier
post-filter, all handled centrally ([`web_link_finder`](#web_link_finder-last-resort-external-search)).

### 📋 Metadata (`fetch_asset_metadata`)

**Listed instruments** use `ottieni_scheda(isin, lingua)`: it scrapes the instrument page in the configured language,
routed by the stored `mic`/`platform`. On `StrumentoNonRisolto` with a stored `provider_params.url`, the scheda is read
from that page (`url_diretto`). It extracts:

- **Name**: the page's `<h1>`, with the language flag appended (e.g., `"ENEL S.p.A. 🇬🇧"`).
- **Type** (`_map_asset_type`): `obbligazione` → BOND, `azione` → STOCK, `etf` → ETF, `etc/etn` → `ETF_COMMODITY`
  (an approximation for an ETN, which the label does not tell apart). Fund labels (`fondi comuni`, `fondo chiuso`,
  `closed-end fund`, …) → FUND; other `obbligazione…` / `bond…` labels → BOND by prefix; unknown labels → no type.
- **Currency**: from the chart API that prices the asset, unset when unknown (see [Currency](#currency)).
- **Ticker**: when the page has one (mainly stocks).

Only the `etf` label arrives as plain `ETF`. The frontend provider-data comparison treats a stored ETF subtype (e.g.
`ETF_STOCK`) as agreeing with it (`isFamilyOnlyProposal` in `frontend/src/lib/utils/assetTypes.ts`).

No description, countries or sectors: they are the asset's profile, which the Borsa Italiana enricher reads from the
same pages (`backend/app/services/enricher_providers/borsa_italiana/`: the bond's sentence, coupons, maturity, issuer,
the share's sector).

**Funds** (`codice_fondo` set) are not on the XMIL scheda, so metadata comes from the **fund detail page**: the fund
**name**, its **currency** and the real **ISIN**. The internal code is stored in `identifier_other` as a JSON-list entry
(`["2FADB…"]`).

### 🔗 `get_asset_url`

Precedence, first match wins:

1. **Funds** with `codice_fondo` → `https://www.borsaitaliana.it/borsa/fondi/dettaglio/{codice_fondo}.html?lang={language}`.
   The generic scheda page does not resolve a fund by ISIN.
2. A stored **`provider_params.url`** → that page, with `lang={language}` appended when missing. It works by
   construction.
3. Otherwise → `https://www.borsaitaliana.it/borsa/search/scheda.html?code={ISIN}&lang={language}`, plus
   `&mic={mic}` and `&platform={platform}` when stored. Without them the bare URL resolves for MTA, MOT, ETFplus,
   SeDeX and MIV, not for EuroTLX.

`lang` follows `provider_params.language` (default `en`).

### 🔁 `resolve_url` (inverse of `get_asset_url`)

The provider opts into the generic **URL → search-item** capability: `resolvable_url_domains = ["borsaitaliana.it"]`
makes `supports_url_resolution` `True`. `resolve_url(url)` recognises two page families and returns, for each, **the
set a normal search would emit**: the IT + EN pair (Italian first), or the row of the user's preferred language alone.

- **Fund detail pages** (`/borsa/fondi/dettaglio/{code}.html`): rows `{identifier: <ISIN from page> or code,
  identifier_type, display_name, currency, type: "FUND", provider_params: {codice_fondo, language}}`.
- **Stock / bond / ETF scheda pages** (`…/scheda/{ISIN}[-{MIC}].html`): rows priced by ISIN. Their `currency` comes
  from one chart-API call shared by every row (`None` if it fails), not from the scheda.

It is only another **entry point**: the orchestration flattens the list and de-dupes by `(identifier, language)`. A
page that is not a recognisable Borsa page (off-domain, no fund code or ISIN path) returns `None`, and so do fetch or
parse errors.

**Too many requests.** A refusal on the fund page, in the market-parameter search (`cerca`) or on the scheda page
leaves as `RATE_LIMITED`, so the core pauses the provider. The link-finder that called `resolve_url` skips that URL
without reporting an error. Only the rows' currency lookup still swallows a refusal (see
[Error Handling](#error-handling)).

So an externally found page URL (from `web_link_finder`, or pasted by a user) becomes a ready-to-create asset with the
right pricing params.

### 🌐 `web_link_finder` (last-resort external search)

`backend/app/services/assets/web_link_finder.py` is a **LibreFolio-level** module, outside the scraping library, so
the choice of external engine stays a LibreFolio concern. It turns a free-text query or ISIN into candidate
**provider-domain** URLs, **only at search time**, when a provider's own search finds nothing. Any failure yields `[]`
and is never fatal.

Its engine, configuration, `hints` and identifier filter are described once, in
[Asset Search & Link-Finder](search_link_finder.md).

!!! warning "Invariant"

    External search is only ever hit during **interactive asset search**. Price fetches (frequent, automated) must
    **never** call `web_link_finder`: an existing asset is priced by its stored `provider_params` (a fund's
    `codice_fondo`), not by search.

---

## 🔌 Technical Details

### HTTP Session

The provider keeps one **shared `Sessione` instance** for all calls (`_get_session`):

- **WAF handling**: the library manages the Imperva WAF cookies.
- **JWT token**: read from the interactive chart page, needed by the `grafici.borsaitaliana.it` API.
- **Rate limiting**: a built-in minimum pause between requests (0.5 s by default).
- **Shutdown**: `shutdown()` closes the session at app teardown.

### `params_schema` (Dynamic UI Form)

| Key | Type | Options | Default | Description |
|-----|------|---------|---------|-------------|
| `language` | `select` | `en` (🇬🇧 English), `it` (🇮🇹 Italiano) | `en` | Language for names, metadata and the provider URL |
| `codice_fondo` | `string` | — | — | Borsa internal fund code (e.g. `2FADB602822`); when set, current/history use the fund NAV path |
| `mic` | `string` | — | — | Market MIC (auto-filled from search, e.g. `ETLX` for EuroTLX, `MOTX` for MOT); routes the instrument page and metadata |
| `platform` | `string` | — | — | Trading platform (auto-filled from search, e.g. `TLX` for EuroTLX); needed by some markets to resolve the page |

`option_labels` give the dropdown its readable labels. Each field also has a short `label`, the form caption
(*Language*, *Fund internal code*, *Market MIC*, *Platform*), and a longer `description` shown as its tooltip; the
frontend translates both under `assets.providerParams.borsa_italiana`.

### Error Handling

| Library Exception | Mapped Error Code | Meaning |
|---|---|---|
| `StrumentoNonRisolto` | `UNSUPPORTED_PAGE` | Instrument found but its market page can't be resolved/read (unhandled market family) — user is invited to open a GitHub issue |
| `StrumentoNonTrovato` | `NOT_FOUND` | ISIN not recognized |
| `DatiNonDisponibili` | `NO_DATA` | No data available (market closed, delisted, or empty window for an illiquid instrument) |
| `RateLimitRaggiunto` | `RATE_LIMITED` | HTTP 429 after the library's own retries, or HTTP 403 (the Imperva WAF blocked the session): `_raise_if_rate_limited()` raises `AssetRateLimitedError`, with no `Retry-After`, and the core pauses the provider ([Provider Pauses](architecture/provider-calls.md#provider-pauses)) |
| `RicercaNonDisponibile` | `FETCH_ERROR` | Search endpoint down |
| `BorsaItalianaErrore` | `FETCH_ERROR` | Generic library error |

The library tells an unknown instrument from a known one with no trades in the window through a `MAX`-period probe, so
an **empty history window** (e.g. an illiquid ExtraMOT bond over 1M) maps to `NO_DATA`, never `NOT_FOUND`.

**Where `RateLimitRaggiunto` is recognised:** current value, history, fund NAV, search, metadata (listed instruments
and funds) and the three lookups of `resolve_url`. During a search, the link-finder skips a URL whose `resolve_url` was
refused without reporting an error; the provider is paused all the same.

Two best-effort enrichments swallow a refusal on purpose: it pauses nothing, and the operation goes on as after any
other failure there.

- The fund-page lookup inside `search()` (`ottieni_dati_fondo`): the fund's rows fall back to its internal code, as an
  `OTHER` identifier.
- The chart-API currency lookup (`_price_api_currency()`), in a listed instrument's metadata and in `resolve_url`'s
  scheda rows: the currency stays unknown.

!!! warning "Known gap: the library sleeps in the provider's thread"

    On an HTTP 429 the library's `Sessione` retries by itself before raising `RateLimitRaggiunto`: three attempts, each
    followed by a `time.sleep` of 2, 4 and 8 s, 14 s in all in the provider's thread. That breaks the rule of the
    [Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/calls.md#too-many-requests). The library is a
    separate package (`borsa-italiana-scraping`): the gap stays until it raises at the first 429. A 403 raises at once.

### Dependencies

```text
borsa-italiana-scraping @ git+https://github.com/Librefolio/borsaItaliana-scraping.git
```

Transitive: `httpx`, `beautifulsoup4`, `lxml`.

---

## 🧪 Test Cases

| Identifier | `provider_params` | Description |
|---|---|---|
| `IT0003128367` | — | ENEL S.p.A. (stock, MTA) |

The provider's `test_cases` property holds only the ENEL case. The fund (`codice_fondo`) and EuroTLX bond
(`US912810TU25`, `{mic: "ETLX", platform: "TLX"}`, USD) scenarios are mocked tests in
`backend/test_scripts/test_services/test_borsa_italiana_funds.py`.

- Search test queries: `"ENEL"` (listed), `"EURIZON NEXT 2.0 DIVERSIFICATO 40 P"` (a fund by its report name).
- `resolve_url` test: `https://www.borsaitaliana.it/borsa/fondi/dettaglio/2FADB602822.html` → IT + EN fund rows with
  ISIN `LU2178929613` and `codice_fondo`.

---

## 🔗 Related Documentation

- 🏗️ [Asset Architecture](architecture/index.md) — Sync pipeline and caching
- 🔎 [Asset Search & Link-Finder](search_link_finder.md) — The generic search stack this provider implements
- 🔌 [Asset Providers Overview](system_providers.md) — All providers comparison
- 📈 [Asset Plugin Guide](../../architecture/patterns/asset_plugin_guide/index.md) — How to create a new provider
