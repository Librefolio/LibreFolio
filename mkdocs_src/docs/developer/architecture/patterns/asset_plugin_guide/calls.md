# 🚦 Calls: Bulk and Too Many Requests

How an asset source provider prices many assets in one request, and how it reports a source's refusal for too many
requests so the core can pause it.

---

## 📦 Current Values in Bulk {: #bulk-current }

Some sources answer many identifiers in one request: Yahoo's quote list, CoinGecko's `/simple/price`. A provider built
on one says so with `supports_bulk_current = True` and implements `get_current_values_bulk(items)`. The core can then
price all its assets with one call instead of one call per asset.

A provider that does not stays on the per-asset path of `get_current_value()`, unchanged.

Each item is an `FACurrentValueRequest` (`backend/app/schemas/prices.py`): the `identifier`, `identifier_type` and
`provider_params` that `get_current_value()` would receive, and a `key` chosen by the core. The answer is a dict:

| The source says | The plugin answers |
|---|---|
| a price for the asset | `answer[item.key] = FACurrentValue(...)`, exactly what `get_current_value()` gives for the same inputs |
| an error for that asset alone (unknown identifier, no price) | `answer[item.key] = AssetSourceError(...)`: the other assets still answer |
| nothing about the asset | leave `item.key` out: the core serves the asset's last stored price |
| «too many requests» for the request | raise `AssetRateLimitedError` for the whole call: the core pauses the provider, as for any call ([Too Many Requests](#too-many-requests)) |
| any other failure of the request | raise `AssetSourceError` for the whole call |

- **One request, never a loop.** Do not implement it as a loop over `get_current_value()`: the core already makes
  those calls, each with its own pause scope (`cooldown_scope()`) and timeout, and a loop inside one call would lose
  both.
- **At most `bulk_current_max_items` items** reach one call: set it to the source's own limit, or to what fits in one
  request URL.
- **Same answer as the single call.** Value, currency and `as_of_date` must match what `get_current_value()` returns
  for the same asset, so the two paths can be swapped freely; a test on one recorded response should show it.
- **Checked at class definition**: `supports_bulk_current` a bool, `bulk_current_max_items` a whole number of at
  least 1, and `True` only beside an override.

```python
class MyProvider(AssetSourceProvider):
    supports_bulk_current = True
    bulk_current_max_items = 50

    async def get_current_values_bulk(self, items):
        try:
            rows = self._client.quotes([item.identifier for item in items])  # one request
        except Exception as error:
            raise_if_rate_limited(error, self.provider_name)
            raise AssetSourceError(f"Bulk quote failed: {error}", "FETCH_ERROR") from error
        by_symbol = {row["symbol"]: row for row in rows}
        answer = {}
        for item in items:
            row = by_symbol.get(item.identifier)
            if row is None:
                continue  # nothing about this asset: the core serves its last stored price
            answer[item.key] = FACurrentValue(value=row["price"], currency=row["currency"], as_of_date=row["date"], source=self.provider_name)
        return answer
```

**Testing.** The test-only `mockprov` reads in bulk: it answers every item as `get_current_value()` would, and records
the keys of each call (`mock_bulk_calls()`, `reset_mock_bulk_calls()`). It leaves out an item whose `provider_params`
hold `mock_bulk_omit`, and refuses the whole call for an item that holds `mock_rate_limited`.

---

## 🚦 Too Many Requests {: #too-many-requests }

When a source refuses for too many requests (an HTTP 429, or a library's own error for it), the core pauses the
provider: `call_provider()` stops calling it for a while. Meanwhile it answers every caller at once with
`AssetRateLimitedError` (`error_code="RATE_LIMITED"`, `retry_after` in seconds), without a thread or any I/O.

| Pause | Default |
|---|---|
| First refusal | 60 s |
| Each refusal in a row | doubles, up to 1 h |
| Jitter | up to 10 % on top |
| A `Retry-After` the source sent | honoured, up to 24 h |

A cached value is still served meanwhile. What each caller returns during a pause is in
[Asset Architecture → Provider Pauses](../../../backend/assets/architecture/provider-calls.md#provider-pauses).

!!! example "Three refusals in a row"

    A source refuses three times in a row with no `Retry-After`: the pauses last about 60 s, 120 s and 240 s
    (each up to 10 % longer). A source that sends `Retry-After: 900` on its first refusal
    is paused for 900 s instead (up to 10 % longer): the `Retry-After` is a floor.

The plugin's part is only to report the refusal:

- **Raise `AssetRateLimitedError`** (`backend/app/services/assets/base.py`), with the source's `Retry-After` in seconds
  as `retry_after` when it sent one. It is an `AssetSourceError`, so an `except AssetSourceError: raise` clause lets
  it through.
- **Never retry or `sleep` in your thread** after a refusal. A retry is one more request to a source that has just
  refused, and a `sleep` holds the provider's thread: the core decides how long to wait. Other transient errors (a
  timeout, a reset connection) may still be retried.
- **Never swallow a refusal** in a handler that otherwise returns `[]` or `None`, such as a best-effort `search()` or
  `fetch_asset_metadata()`: the refusal would read as "no result", and the provider would never be paused.

??? info "Which shipped handlers report a refusal"

    Yahoo Finance's search (with the currency lookup it makes for each result) and metadata, justETF's metadata, and
    Borsa Italiana's metadata and `resolve_url` let a refusal through. The two Borsa Italiana enrichments that still
    swallow one, on purpose, are listed on
    [its page](../../../backend/assets/provider_borsa_italiana.md#error-handling).

### 🧰 Helpers

| Helper (`assets/base.py`) | Use |
|---|---|
| `rate_limited_from_response(response, provider_name, scope=None)` | An `httpx` or `requests` response: an `AssetRateLimitedError` when it is an HTTP 429, with its `Retry-After`; else `None` |
| `rate_limited_from_exception(error, provider_name, scope=None)` | A caught exception: an `AssetRateLimitedError` when it is one already, when its `response` is an HTTP 429, or when its message names a 429 (details below); else `None` |
| `raise_if_rate_limited(error, provider_name, scope=None)` | The first line of an `except`: raises the refusal (`from error`) and lets every other error go on to the plugin's own handling |

??? info "What `rate_limited_from_exception` recognises"

    - **A response.** Its `response` is an HTTP 429 (`requests.HTTPError`, `httpx.HTTPStatusError`); the
      `Retry-After` is kept.
    - **A message**, for libraries without an error class of their own. In any case: «status 429», «status code 429»,
      «HTTP 429», «HTTP Error 429» (urllib), or the reason phrase «Too Many Requests» (requests' «429 Client Error:
      Too Many Requests», httpx's «Client error '429 Too Many Requests'»).
    - In a message, 429 counts only as a whole number, and a colon may precede it («status: 429»).

A library with an error class of its own is translated in the plugin, as Yahoo Finance does with yfinance's
`YFRateLimitError` and Borsa Italiana with the library's `RateLimitRaggiunto`:
`raise AssetRateLimitedError("…") from error`.

Mind what the library does before it raises: Borsa Italiana's library retries a 429 by itself and sleeps in the
provider's thread, a known gap ([Borsa Italiana Provider](../../../backend/assets/provider_borsa_italiana.md#error-handling)).

### 🎯 Narrowing a pause: `cooldown_scope()`

A refusal pauses the whole provider. A provider that reaches many independent sites overrides
`cooldown_scope(identifier, identifier_type, provider_params)` and returns the part of itself a pause should cover.
The CSS Scraper returns the host of the page URL (lowercase, without the port), so a site that refuses pauses itself
and not the other sites.

- The callers that have an identifier (live price, refresh, metadata refresh, probe) ask the hook before every call:
  it must do no I/O. A hook that raises is logged, and the pause then covers the whole provider.
- The scope never holds a secret: it is computed outside the masking, keys the pause registry and appears in its log
  lines ([Secrets](contract.md#secrets)).
- Search and `resolve_url` have no identifier, so no scope: they check and record the provider-wide pause. That is a
  key of its own: a site's pause does not hold up a search, nor does a refused search pause the sites.
- An error raised with `scope=` should carry the hook's value: the core checks a pause under the hook's scope, and
  records a refusal under the error's scope (the hook's when the error has none).

### 💡 Example

```python
from backend.app.services.assets.base import AssetSourceError, raise_if_rate_limited


class MyProvider(AssetSourceProvider):
    async def get_current_value(self, identifier, identifier_type, provider_params):
        try:
            raw = self._sync_client.fetch(identifier)  # raises requests.HTTPError on a 4xx/5xx
        except Exception as error:
            raise_if_rate_limited(error, self.provider_name)  # a 429 leaves as RATE_LIMITED: no retry, no sleep
            raise AssetSourceError(f"Quote failed for {identifier}: {error}", "FETCH_ERROR") from error
        ...

    async def fetch_asset_metadata(self, identifier, identifier_type, provider_params=None):
        try:
            info = self._sync_client.fetch_info(identifier)
        except Exception as error:
            raise_if_rate_limited(error, self.provider_name)  # a refusal is not "no metadata"
            return None
        ...
```

### 🧪 Testing a refusal

The test-only `mockprov` refuses for too many requests on demand:

- an asset whose `provider_params` hold `mock_rate_limited` — a number of seconds, sent as the `Retry-After`, or
  `true` for none — is refused by `get_current_value()`, `get_history_value()` and `fetch_asset_metadata()`;
- the search query `lf-rate-limited` is refused, with a `Retry-After` of 30 s.

!!! warning "The pause is real and outlives the test"

    The pause that follows holds for the whole process. Use these modes in in-process tests only, where the test
    replaces `PROVIDER_COOLDOWNS` (`backend/app/services/platform/provider_cooldown.py`) with a fresh `Cooldowns`, so
    no pause outlives it. Never use them on a shared test backend, where the pause would outlive the test.
