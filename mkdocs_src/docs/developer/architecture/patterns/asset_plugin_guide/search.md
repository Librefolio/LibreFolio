# 🔎 Asset Search

The `search(query)` method allows users to **discover assets** by name, ticker, or ISIN across several providers
simultaneously. This page covers how a search runs, the order of its results, the search and probe endpoints, and the
quote base a provider can suggest.

---

## ⚙️ How It Works

1. User types a query in the UI (e.g., "Apple", "MSCI World", "IE00B4L5Y983").
2. Frontend calls the streaming endpoint `GET /api/v1/assets/provider/search/stream?q=Apple&providers=…` with the
   providers selected in the dialog; the batch `GET /api/v1/assets/provider/search` only as a fallback when the
   stream is unavailable.
3. Backend queries **the requested providers in parallel** via `AssetSearchService.search_stream()` (batch:
   `AssetSearchService.search()`, `asyncio.gather`). Without `providers` (a direct API call), it queries every
   registered provider but the test-only ones (`_default_search_codes()`).
4. Providers that don't implement search (default raises `NOT_SUPPORTED`) are silently skipped.
5. Results are aggregated and returned to the user, provider by provider, in the [search order](#search-order).

```mermaid
flowchart LR
    UI["Search box"] -->|"stream (or batch)"| API["/assets/provider/search"]
    API --> SVC["AssetSearchService"]
    SVC --> P1["provider A"]
    SVC --> P2["provider B"]
    P1 --> R["results in search order"]
    P2 --> R
```

---

## 🥇 Search Order {: #search-order }

`services/assets/provider_policy.py` decides the order, from what each provider declares and what the instance
overrides:

| Rule | Effect |
|---|---|
| **The tier** (`tier`) | Premium providers come first, but only when at least one is available. No shipped provider is premium, so without one the tier changes nothing. |
| **The priority** (`search_priority`) | Inside a tier, lower first; ties keep the registry's order. |
| **The instance's overrides**, read at every call (`config/plugins.py`) | `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` makes exactly the listed providers premium; `LIBREFOLIO_ASSET_PROVIDERS_ORDER` puts the listed providers first, in its order. A code that no provider has is ignored and logged once. |

**Switched off by the instance.** With `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` set, a provider it does not list is absent
everywhere: the registry finds it nowhere (`AbstractPluginRegistry._switched_off`, beside the test-only rule), so no
list, search, assignment, setting or call reaches it.

- A new plugin therefore stays off on such an instance until the administrator lists it.
- Exchange-rate providers have the twin `LIBREFOLIO_FX_PROVIDERS_ENABLED`, which never switches off `MANUAL`.

**What the endpoints return.** `GET /assets/provider` shows each provider's effective `tier` and `priority`. The
non-streaming search (`GET /assets/provider/search`) returns the results in this order; the streaming one sends them
as they arrive.

The frontend orders streamed results the same way as they land (`frontend/src/lib/features/assets/assetSearchSections.ts`,
from the `tier` and `priority` of that list): premium first, then lower priority, with a stable sort. With every
provider at its defaults, the list keeps the order of arrival.

Only when a premium provider took part in the search does the dropdown split it into a **Premium** section and a
closed community section; otherwise it is one list.

---

## 🔌 Provider Support

| Provider | `search()` | `test_search_query` | `get_asset_url` | Notes |
|----------|-----------|---------------------|:---:|-------|
| **Yahoo Finance** | ✅ | `"Apple"` | ✅ | Full ticker search with the core query cache (15 min TTL) |
| **JustETF** | ✅ | `"iShares Core S&P 500"` | ✅ | ISIN-based search across cached ETF list; a row per currency, or only the user's `preferred_currency` ([Shipped Plugins](../plugin_settings/index.md#shipped-plugins)) |
| **CoinGecko** | ✅ | `"bitcoin"` | ✅ | Coin search; bulk current values (`supports_bulk_current`) |
| **CSS Scraper** | ❌ | `None` | ✅ | No search — URL must be provided manually |
| **Scheduled Investment** | ❌ | `None` | — | Synthetic provider, no external search |
| **Borsa Italiana** | ✅ | `"ENEL"` | ✅ | Full search on borsaitaliana.it; funds price by `provider_params.codice_fondo`; search and `resolve_url` emit IT + EN rows, or only the user's `preferred_language` |

!!! info "`supports_search` detection"

    The `list_providers` endpoint reads the instance's `supports_search` property. Its default derives from `test_search_query` (`None` means no search), and a provider may override it (Scheduled Investment does). A local property, so it avoids cold-start HTTP calls.

---

## 🧵 Last-resort external fallback (optional) {: #last-resort-fallback }

A provider can go beyond its own on-site search. When `search()` returns **0** results, the orchestration can fall
back to an external engine (`web_link_finder`, `ddgs` by default) to find candidate **provider-domain** URLs, then
resolve them back into search-items.

- **Opt in.** The provider sets `resolvable_url_domains` and implements `resolve_url(url)` (see the
  [Optional overrides](contract.md#optional-override) list).
- **Hints.** The caller may also pass **`hints`** (extra identifiers/names, e.g. from a broker report) to narrow the
  external query and post-filter the results by known identifier.

`resolve_url` is an alternate entry point into **interactive search**, not into pricing. It may return:

- one search-item dict;
- a list of search-item dicts when one page maps to several canonical choices;
- `None` when the URL is not recognised.

The search layer flattens lists and de-duplicates by `(identifier, language)`. Borsa Italiana uses this to return the
**IT + EN** canonical set for a fund or scheda page, or only the row of the user's preferred language.

This whole stack — the `web_link_finder` module, the two-stage "stringone", and the identifier post-filter — is
documented on its own page:

- 🔎 **[Asset Search & Link-Finder](../../../backend/assets/search_link_finder.md)** — the generic
  three-layer resolution (on-site → link-finder → `resolve_url`), config, and invariants.

!!! warning "Never on price fetches"

    The external stack is interactive-only. Once an asset exists it must be priced by its stored
    identifier / `provider_params`, never by re-searching. For Borsa Italiana funds, the stored
    `provider_params.codice_fondo` is the price key; the ISIN is descriptive/identity data, not the
    NAV lookup key.

---

## 🧾 Alternative identifiers

`Asset.identifier_other` is a JSON list (`list[str]`) of soft or technical identifiers. Use it for alternate broker
labels and provider-specific codes that do not deserve a first-class identifier column.

Provider metadata patches should return a list, not a scalar. For example, Borsa Italiana fund metadata stores the
internal fund code as `identifier_other=["2FADB…"]` while pricing uses `provider_params.codice_fondo`.

---

## 🌐 API Endpoints

**Standard search** (returns all results at once):

```http
GET /api/v1/assets/provider/search?q=Apple&providers=yfinance,justetf
```

**Streaming search** (Server-Sent Events — results arrive as providers respond):

```http
GET /api/v1/assets/provider/search/stream?q=Apple&providers=yfinance,justetf
```

**Query parameters** (both endpoints):

- `q` (required): Search query, min 1 character
- `providers` (optional): Comma-separated provider codes. Default: all providers with search support.

**Response** (standard):

```json
{
  "query": "Apple",
  "total_results": 5,
  "results": [
    {
      "identifier": "AAPL",
      "display_name": "Apple Inc.",
      "provider_code": "yfinance",
      "currency": "USD",
      "asset_type": "stock",
      "provider_url": "https://finance.yahoo.com/quote/AAPL"
    }
  ],
  "providers_queried": ["yfinance", "justetf"],
  "providers_with_errors": [],
  "providers_not_configured": []
}
```

- Searches are executed **in parallel** — one slow provider won't block others.
- Provider-specific errors are logged but don't fail the entire request; they are reported in
  `providers_with_errors` for debugging.
- `provider_url` is generated by the provider's `get_asset_url()` method (if implemented).

**A provider that is not called.**

| Why | Standard search | Stream's `provider_error` event |
|---|---|---|
| Not configured: a required setting without a value ([NOT_CONFIGURED](../plugin_settings/runtime.md#not-configured)) | Listed in `providers_with_errors` and in `providers_not_configured`; the search box then offers **Configure** for it | `error_code: "NOT_CONFIGURED"` |
| Paused after «too many requests» ([Too Many Requests](calls.md#too-many-requests)) | Listed in `providers_with_errors` | `error_code: "RATE_LIMITED"` and `retry_after` |

The stream's `provider_error` carries an `error_code` for every `AssetSourceError`, the provider's own codes included
(`SEARCH_ERROR`, for example); an error of any other type has none.

**Extra fields of each result** (the stream's `provider_results` event carries them too):

- `quote_base_suggestion` is the plugin's [quote base suggestion](#quote-base-suggestion) for the line, `null` when it
  gives none.
- `icon_url` is the asset's icon when the plugin's result dict gives one: an `http(s)` address or a path of this
  instance; `null` otherwise. Anything else is dropped quietly (an icon is decoration; the result stays).
- The search box draws `icon_url` in the row, before the name, in place of the asset type's icon.

---

## 🧪 Probe Endpoint

After a provider is configured, use the **probe** endpoint to dry-run test it:

```http
POST /api/v1/assets/provider/probe
```

This runs selectable operations (`current_price`, `history`, `metadata`) without persisting anything. See
[Asset Architecture](../../../backend/assets/architecture/provider-calls.md#provider-probe) for details.

---

## 🔢 Quote Base Suggestion {: #quote-base-suggestion }

An asset's `quote_base_quantity` (**Units per single price** in the asset form) says how many units one market price
refers to: the holding value is `quantity / quote_base_quantity × price` (`compute_holding_value()` in
`backend/app/services/financial_math/valuation.py`). It is 1 for most lines.

A line quoted in a minor unit needs more. Yahoo Finance reports a London line quoted in pence with the currency `GBp`,
and LibreFolio stores the code as `GBP` with the numbers unchanged, so the asset needs a quote base of 100, or every
price counts 100 times.

!!! example "A line quoted in pence"

    You hold 200 shares; the source quotes 500 `GBp`. With a quote base of 100 the holding is
    200 / 100 × 500 = 1,000 GBP. With a quote base of 1 it would read 100,000 GBP.

A plugin whose source says so can suggest the quote base, as an `FAQuoteBaseSuggestion`
(`backend/app/schemas/provider.py`), a `StrictModel`, so an unknown key is refused:

| Field | Type | Meaning |
|---|---|---|
| `quantity` | `int`, required, at least 1 | The units one price refers to: 100 for a line quoted in pence. 1, «per unit», is a valid suggestion too |
| `quote_currency` | `str \| None` | The quote currency as the source reports it, not normalized (`GBp` stays `GBp`): why the quantity is suggested |

### 📤 Where a plugin gives it

Two places, both optional:

- **In a search result**: add the key `quote_base_suggestion` to the search-item dict, as a dict
  (`{"quantity": 100, "quote_currency": "GBp"}`) or as an `FAQuoteBaseSuggestion`. `AssetSearchService` validates it
  into `FAProviderSearchResultItem.quote_base_suggestion`, in the standard search and in the stream.
- A search suggestion that does not validate is dropped with a warning in the log,
  `Search result: quote_base_suggestion dropped`, naming the provider and the identifier; the result itself stays.
  Without the key, the field is `null`.
- **`suggest_quote_base(identifier, identifier_type, provider_params=None)`**: an `async` method beside
  `fetch_asset_metadata()`, returning an `FAQuoteBaseSuggestion` or `None`. The base class returns `None` without any
  I/O.

**Suggest only what your own data says.** Return a suggestion when the source itself tells the unit, as Yahoo
Finance's `GBp` does, and `None` otherwise.

`MINOR_UNIT_FACTORS` (`backend/app/utils/currency_units.py`) lists the minor units a provider may report, exactly as
reported, with their factor: only `GBp`, 100, today. `minor_unit_factor(currency)` gives the factor of a reported
code, or `None`; [Yahoo Finance](../../../backend/assets/provider_yahoo_finance.md#quote-base-suggestion) builds its
suggestion from it.

### ⏱️ When the core asks `suggest_quote_base()`

- **Only in the probe's `metadata` operation** (`POST /api/v1/assets/provider/probe`), with the arguments of
  `fetch_asset_metadata()`, once that call has answered, with a patch or `None`.
- The answer is `ProbeMetadataResult.quote_base_suggestion`, beside `patch_data` and never inside it; its time counts
  in the operation's `execution_time_ms`.
- **After the metadata, never in parallel**: through `call_provider()`, in your provider's thread and under the
  metadata's cooldown scope, with a timeout of its own, 5 s.
- When a pause after «too many requests» ends, `call_provider()` lets one trial call through
  ([Provider Pauses](../../../backend/assets/architecture/provider-calls.md#provider-pauses)), and that call goes to the metadata.
- **Not at all** when the metadata call failed (an error, a refusal, a timeout), or when your class keeps the base
  class's method.
- **Best-effort**: an error, a refusal, a timeout or an answer that does not validate gives `null`, logged at info
  level (`Probe: no quote base suggestion`); the metadata result stays as it was.
- **Nowhere else**: not in the metadata request (`POST /api/v1/assets/provider/probe`, the "Ask the provider" flow),
  nor in the price refresh.

!!! warning "Never write the quote base on an asset"

    The core only returns a suggestion: it never writes one on an asset. Keep it that way, and never set
    `quote_base_quantity` in the `FAAssetPatchItem` your `fetch_asset_metadata()` returns: the metadata refresh writes
    that patch on stored assets without asking.

### 🖥️ What the asset form does with it

- A picked search result writes its suggestion into **Units per single price**, as it writes the name.
- The `metadata` probe's suggestion becomes a ticked row of the **Provider Data Comparison** dialog when it differs
  from the field.
- Without a suggestion, the form proposes the type's default (100 for a `BOND`, 1 otherwise).
- A probe of the same line whose suggestion came back `null` reuses the last one the form received for that line.
- The suggestion reaches the form only by the user's hand (a pick, **Apply Selected**), and the asset only when it is
  saved: see [Asset Identity](../../../frontend/components/features/asset-identity.md#quote-base-proposal).

### 🧪 Testing

The test-only `mockprov` answers the search query `lf-minor-unit` (`MINOR_UNIT_QUERY`) with one `GBp` `STOCK`,
`MOCK_MINOR_UNIT` (`MINOR_UNIT_IDENTIFIER`), carrying `{"quantity": 100, "quote_currency": "GBp"}`. Its
`suggest_quote_base()` gives the same for that identifier and `None` for any other.

`./dev.py test services quote-base-suggestion` pins the contract without a server, and
`./dev.py test api assets-provider` its HTTP side.
