# 🌐 API & Frontend Communication

How the SvelteKit frontend talks to the FastAPI backend: a TypeScript client generated from the backend's OpenAPI
schema, so that the types of both sides stay the same.

## 🏗️ Architecture

The backend code is the source: its OpenAPI schema is generated from it, and the frontend client from the schema.

```mermaid
flowchart LR
    Backend[FastAPI backend] -- "app.openapi()" --> OpenAPI[openapi.json]
    OpenAPI -- "openapi-zod-client" --> TSClient[generated.ts]
    Frontend[SvelteKit frontend] -- "typed call" --> TSClient
    TSClient -- "HTTP request" --> Backend
    TSClient -- "Zod check of the response" --> Frontend
```

---

## 🔄 Sync the client after an API change

After any change of a route or a Pydantic model, run from the repository root:

```bash
./dev.py api sync     # schema export + client generation (recommended)
./dev.py api schema   # schema export only
./dev.py api client   # client generation from the exported schema only
```

1. **Schema export**: `./dev.py api schema` imports the application in a temporary process
   (`scripts/list_api_endpoints.py`) and writes `app.openapi()` to `frontend/src/lib/api/openapi.json`, and the Tool
   contracts to `frontend/src/lib/api/tool-contracts.openapi.json`. It starts no server, so it works whatever the
   instance serves.
2. **Client generation**: `./dev.py api client` runs `npm run generate-api` in `frontend/`, which writes
   `frontend/src/lib/api/generated.ts` in four steps:
    - `scripts/sanitize-openapi-descriptions.mjs` neutralizes the descriptions (rule 4 below);
    - `openapi-zod-client` generates the client;
    - `scripts/fix-openapi-discriminators.mjs` and `scripts/tools-fix-main-discriminators.mjs` fix the discriminated
      unions (rule 2 below);
    - `npm run generate-tools` generates the Tool codecs.

`--tools-only` on any of the three commands handles only the Tool contracts, without importing the API application
([Tool plugins](../architecture/patterns/tool_plugins/index.md)). `openapi.json` and `generated.ts` are generated files,
ignored by git: never edit them by hand.

??? info "The schema route and the API pages"

    `./dev.py api schema` does not depend on `LIBREFOLIO_API_DOCS`. The `/api/v1/openapi.json` route, like the Swagger
    UI and ReDoc pages, exists only on debug and test instances ([Interactive Documentation](index.md#interactive-documentation)).

---

## 🖥️ Call the API from the frontend

`$lib/api` exports `zodiosApi`, the generated client built on Axios, and `schemas`, the Zod schemas:

```typescript
import { zodiosApi, schemas } from '$lib/api';
import type { z } from 'zod';

type Broker = z.infer<typeof schemas.BRReadItem>;

// The response is checked against its Zod schema, and typed
const brokers = await zodiosApi.get('/api/v1/brokers');
```

- **Types**: one Zod schema per Pydantic model (`BRReadItem`, `FACurrentPriceResponse`…), from which TypeScript types
  are derived.
- **Runtime check**: `zodiosApi` validates every **response** with Zod (`validate: 'response'` in
  `frontend/src/lib/api/zodios-client.ts`); request parameters are trusted.
- **Calls**: by path (`zodiosApi.get('/api/v1/…')`, `zodiosApi.post(…)`), or by the alias the generator derives from
  the route (`zodiosApi.list_brokers_api_v1_brokers_get()`).

When a field is renamed in the backend, the next `api sync` changes the types, and the frontend's type check
(`./dev.py front check`) fails where the old name is still used, instead of a crash at run time.

---

## 📜 Contract Rules

Four rules the pipeline depends on. Breaking one of the first three fails the **frontend build**, not a backend
test. Rule 4 has a backend guard of its own: what it breaks can pass the build and fail only when the browser loads
the client.

### 1. Every endpoint declares `response_model`

The generated client is only as typed as the OpenAPI schema: an endpoint without an explicit `response_model` Pydantic
schema degrades to `unknown`. The deliberate exceptions are endpoints that return no JSON document:

- the SSE stream `GET /assets/provider/search/stream`;
- binary downloads (`FileResponse` under `/uploads/file/…`, `/brokers/import/files/…/download`): inline only for the
  safe types of `INLINE_SAFE_MEDIA_TYPES`, an attachment otherwise
  ([How a file is served](../architecture/security/endpoints.md#file-serving));
- a handful of `dict` returns.

### 2. New discriminated-union members register in `fix-openapi-discriminators.mjs`

Pydantic discriminated unions (`Annotated[A | B, Field(discriminator="kind")]`) generate correct OpenAPI, but
`openapi-zod-client` exports each member as `const Member: z.ZodType<Member> = …`. That annotation **hides the
`ZodObject` methods** that `z.discriminatedUnion` needs, and the client fails to compile.

`frontend/scripts/fix-openapi-discriminators.mjs` strips the annotation for the schemas listed in its
`discriminatedSchemas`, letting TypeScript infer the concrete type while keeping the exported alias. It **throws** if
a listed schema is not found exactly once, so a stale entry fails loud.

> When you add a member to a discriminated union, add its schema name to `discriminatedSchemas` in
> `frontend/scripts/fix-openapi-discriminators.mjs`, then re-run `./dev.py api sync`.

### 3. Discriminator fields carry an explicit `enum`

The discriminator field of each union member pins its value with `Field(json_schema_extra={"enum": [...]})`:

```python
class SchedulerLogCurrentPriceEntry(BaseModel):
    job: Literal["current_price"] = Field(json_schema_extra={"enum": ["current_price"]})
```

Without the extra, the discriminator has no enum constraint and the generated client fails to compile. The pattern
is used across `schemas/signals/`, `schemas/ai_export_runtime.py`, `schemas/risk/` (with
`schemas/risk/scenarios.py`), `schemas/settings.py`, `schemas/portfolio/` and `schemas/tools.py`.

### 4. Descriptions must survive the client generator

`openapi-zod-client` (1.18.3, with `--export-types --with-docs --with-description`) pastes the descriptions of the
OpenAPI document (model docstrings, `Field(description=…)`, endpoint docstrings) into `generated.ts` **without
escaping them** for JavaScript:

| Where the text lands in `generated.ts` | Written as | Must not contain |
|---|---|---|
| `.describe()` of a property, of list items or dictionary values, of a parameter (trimmed): text with a line break | raw template literal | a backtick, `${` (becomes a substitution), a backslash |
| the same: one-line text | raw double-quoted string | a double quote, a backslash (a backtick is fine) |
| endpoint description, non-2xx response descriptions, request-body description | template literal written by Handlebars, which HTML-escapes backticks and quotes | `${`, a backslash |
| JSDoc inside an exported type (inline fields, list items, union members) | `/** … */` comment | `*/` in the description, `pattern`, `enum`, `default` or examples |

Before the generator runs, `frontend/scripts/sanitize-openapi-descriptions.mjs` rewrites every `description` of
`openapi.json`: a backtick becomes an apostrophe and `${` becomes `$ {`. A backslash, a double quote in a one-line
text and `*/` are not neutralized.

!!! warning "What a broken text does"

    In a multi-line `.describe()` a pair of backticks is a syntax error, and a doubled backtick pair parses as a tagged
    template that throws `TypeError: "…" is not a function` when the client loads: every page of the app goes blank.
    A backslash is a syntax error (`\x`, `\u`, a trailing one) or a silently changed text.

**Which text a field carries:**

- A property that is a `$ref` carries the docstring of the model or enum it references; a description set on the
  field itself is **ignored**.
- List items and dictionary values work the other way round: a description beside the reference is written, the
  model's docstring is not.
- A model whose docstring spans lines is harmless only while no schema uses it directly as a field.

**The guard**: `backend/test_scripts/test_schemas/test_openapi_client_text.py`, run with
`./dev.py test schemas openapi-client-text`. It reads `app.openapi()`, the same source as `api sync`, before any
sanitizing, and fails naming the field, the form and the character. It is conservative: it may flag a text the
current client would not carry, but never misses one. It also fails when the generator version in
`frontend/package-lock.json` (1.18.3) or the `generate-api` flags change: re-verify these rules before moving it.

> When the guard is red: keep a model docstring or field description on one line without `"` or `\`, or rephrase it
> without backticks, `${` and `\`; move a long explanation into a code comment. Never put `*/` in the description,
> `pattern`, `enum`, `default` or examples of any schema.

---

## 🗜️ Response Compression

Starlette's `GZipMiddleware` (`minimum_size=1024`, `compresslevel=6`) is the `gzip` entry of `MIDDLEWARE_STACK`
(`backend/app/services/platform/middleware.py`): inside `activity`, `request_id` and `security_headers`, outside
`cors` (the whole stack: [Steps and Middleware: the Contract](../architecture/overview/startup.md#lifecycle-contract)).
`install_middleware(app)` puts it on the whole application, so it covers the API JSON, the SvelteKit bundle and the
documentation served by the same process.

- **When**: only when the request's `Accept-Encoding` contains `gzip`. Browsers send it and decompress transparently,
  so frontend code never handles compressed bytes.
- **Headers**: a compressed response carries `Content-Encoding: gzip`; its `Content-Length` is the compressed size,
  and a streamed response drops it. `Vary: Accept-Encoding` is added to every response eligible for compression
  (1 KiB or more, or streamed), whether or not the client asked for gzip, so a cache keeps the two variants apart.
- **Off the event loop**: a body chunk of 128 KiB or more is compressed in a worker thread.

??? info "What is never compressed"

    - bodies under 1 KiB sent in one piece;
    - responses that already declare a `Content-Encoding`, and `206 Partial Content` range replies;
    - Server-Sent Events (`text/event-stream`, such as `GET /assets/provider/search/stream`);
    - AVIF, GIF, JPEG, PNG and WebP images, WOFF and WOFF2 fonts, audio, video, gzip or zip archives, gRPC;
    - JSON lines (`application/x-ndjson`, the Tool stream): compressed, a line would wait in the compressor instead
      of reaching the browser.

    SVG is text and is compressed.

`curl` sends no `Accept-Encoding` by default and gets the uncompressed body. With `--compressed` it asks for gzip and
decompresses transparently. From a host terminal, against a debug server (`./dev.py server --debug`, the only kind
that serves `/api/v1/openapi.json`):

```bash
# Print the response headers of the compressed variant (Content-Encoding, Vary)
curl -s --compressed -D - -o /dev/null http://localhost:6040/api/v1/openapi.json
```

---

## 📡 Notable Endpoints

### `POST /api/v1/assets/prices/current` — Bulk Current Price {: #post-apiv1assetspricescurrent-bulk-current-price }

Returns the **current price** of each asset in a list: the assigned provider's latest quote, or the last close stored
in the database when no provider answers. The Assets list (live prices on cards and table rows) and the asset detail
page (price summary and chart head) poll it: see [Live Prices](../frontend/components/features/live-ticker/polling.md#polling).

| Part | Content |
|---|---|
| Request body | `List[int]`: asset IDs; more than 1000 (`MAX_BULK_ITEMS`) are refused with HTTP 422 before any read |
| `range_start` (optional query) | Each item also carries `range_change` (`FARangeChange`: `reference_date`, `change_abs`, `change_ratio`), the change from the range's reference price to the current one |
| `target_currency` (optional query, with `range_start`) | The currency of `range_change`: the reference converted at its own day's rate, the price at today's; null when a rate is missing. The quotes stay in their own currency |
| Response | `FACurrentPriceResponse`, a `BaseBulkResponse`: one `results` item per requested ID, in request order; `success_count`, the items that carry a `value`; `errors`, always empty here |

A per-asset problem goes in the item's `error`; a failure of the whole call is an HTTP 500. `value` is a decimal
string, `as_of_date` a date (`YYYY-MM-DD`), not a timestamp.

```json
{
  "results": [
    {"asset_id": 1, "value": "123.45", "currency": "EUR", "as_of_date": "2026-04-10", "source": "provider:justetf", "error": null, "error_code": null, "retry_after": null},
    {"asset_id": 2, "value": "98.32", "currency": "USD", "as_of_date": "2026-04-09", "source": "db:last_known", "error": null, "error_code": "RATE_LIMITED", "retry_after": 1834.6},
    {"asset_id": 3, "value": null, "currency": null, "as_of_date": null, "source": null, "error": "No price data available", "error_code": null, "retry_after": null}
  ],
  "success_count": 2,
  "errors": []
}
```

**Resolution**, per asset, all assets in parallel (`get_current_prices_bulk` in
`backend/app/services/assets/price_query.py`):

```mermaid
flowchart TD
    A[Asset ID] --> P{Provider assigned<br/>and not paused?}
    P -- yes --> Q[get_current_value<br/>or cached quote]
    Q -- usable quote --> R1["source: provider:CODE"]
    Q -- fails / times out / unusable --> D
    P -- no --> D{Close stored<br/>in PriceHistory?}
    D -- yes --> R2["source: db:last_known"]
    D -- no --> R3["value: null + error"]
```

1. **Provider**: `get_current_value()`, at most five calls at a time, ten seconds each, answered with
   `source: "provider:<code>"`. A provider that reads in bulk is asked once per group of its assets
   ([Current Values Read in Bulk](../backend/assets/architecture/current-quotes.md#bulk-current-reads)).
2. **Fallback**: with no usable provider, when its call fails or times out, or when its quote is one no price column
   can keep, the latest close stored in `PriceHistory` that reads a number (one stored as ±inf is passed over), with
   `source: "db:last_known"`.
3. **Nothing**: with no stored price either, `value` is `null` and `error` is `No price data available`, or
   `Asset not found` for an unknown ID.

??? info "The quote as the price columns keep it"

    A quote is answered as `storable_current_value()` keeps it: in its own form when the history's truncation
    (12 decimal places, then 15 significant digits, rounded down) leaves it unchanged (`101.5` stays `101.5`),
    truncated otherwise (`65432.1234567890999` → `65432.123456789`).

    A quote no column can keep is never answered, cached or written: not finite, more than 12 digits before the
    decimal point, non-zero but 0 once truncated (such as `1E-13`), or not above 0.

??? info "Cache and what \"current\" means for a provider"

    Only a usable quote is cached, for two minutes or the provider's longer interval (`current_min_refresh_seconds`);
    a cached one is answered the same way. What "current" means is up to the provider:

    - **JustETF** answers EUR with a real-time gettex quote, kept up to date by a WebSocket feed per ISIN; otherwise
      (other currencies, or no quote) with the latest daily quote of its chart API.
    - **Yahoo Finance** reads `regularMarketPrice` (then `currentPrice`, `previousClose` or
      `regularMarketPreviousClose`) from its v7 quote list, one request for all its assets
      ([Current Values in Bulk](../backend/assets/provider_yahoo_finance.md#bulk-current)), or from `ticker.info` when
      that internal of yfinance is missing.

??? info "A provider paused after «too many requests»"

    A paused provider is not called at all, and one that refuses is paused
    ([Provider Pauses](../backend/assets/architecture/provider-calls.md#provider-pauses)). The item then also carries
    `error_code: "RATE_LIMITED"` and `retry_after`, the seconds until the provider may be called again (asset 2 above),
    whether it falls back to the database or ends with no price.

!!! warning "The call writes to the database"

    A provider quote dated today creates today's `PriceHistory` row (open, high, low and close all equal to the quote)
    or extends it (`high` and `low` widened, `open` set if missing, `close` replaced). A database fallback is never
    written back.

### 🔎 `GET /api/v1/assets/provider/search` and `/search/stream` — Asset Search

Both search, in parallel, every provider with search support, or those named in `providers`, for the signed-in user:
each provider receives that user's personal plugin settings, such as justETF's preferred currency
([Plugin Settings](../architecture/patterns/plugin_settings/declaring.md#scopes)). A provider that fails never fails the
request; the answer says which one, and why.

| Route | Answer |
|---|---|
| `/search` | `FAProviderSearchResponse` once every provider is done: `results`, `providers_queried`, `providers_with_errors` (every provider that failed) and `providers_not_configured` (those not called because a required setting has no value, `NOT_CONFIGURED`; empty otherwise) |
| `/search/stream` | Server-Sent Events: one per provider as soon as it finishes, then `done`. No `response_model` (rule 1), so its events are not in the generated client |

```text
data: {"event": "provider_results", "provider_code": "justetf", "results": [...]}

data: {"event": "provider_error", "provider_code": "my_provider", "error": "Provider my_provider is not configured: api_key missing", "error_code": "NOT_CONFIGURED"}

data: {"event": "provider_error", "provider_code": "yfinance", "error": "Provider yfinance is paused after too many requests: 1835 s left", "error_code": "RATE_LIMITED", "retry_after": 1834.6}

data: {"event": "done", "total_results": 12, "providers_queried": [...], "providers_with_errors": [...]}
```

- `provider_error` carries `error_code` for every `AssetSourceError`: `NOT_CONFIGURED`, `RATE_LIMITED` with
  `retry_after`, or the provider's own code, such as `SEARCH_ERROR`. An error of any other type has neither field.
- The search box, `AssetSearchAutocomplete.svelte`, reads the stream and falls back to `/search` only when the stream
  is unavailable; for each provider not configured it shows a row with **Configure**.

Details: [Interactive Search Stack](../backend/assets/architecture/provider-calls.md#interactive-search).

---

## 🔗 Related

- 📖 **[API Reference](index.md)**: the routers, the interactive pages, the instance-wide guards
- 🧪 **[API Testing with cURL](curl-testing.md)**: call the API from a terminal
- 🔄 **[Developer Workflow](../dev_workflow.md)**: every `dev.py` command
