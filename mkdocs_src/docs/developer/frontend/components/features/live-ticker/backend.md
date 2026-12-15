# ⚙️ Backend {: #backend }

`POST /api/v1/assets/prices/current` takes a list of asset ids and answers `FACurrentPriceResponse` (`results`,
`success_count`). `get_current_prices_bulk` (`backend/app/services/assets/price_query.py`) resolves every asset in
parallel:

```mermaid
sequenceDiagram
    participant Page as Live poll
    participant API as POST /assets/prices/current
    participant Prov as Assigned provider
    participant DB as PriceHistory

    Page->>API: [asset_ids]
    opt provider assigned, no quote in the cache (2 min, or the provider's interval)
        API->>Prov: get_current_value(), 10 s timeout (one get_current_values_bulk per group for a bulk provider)
        Prov-->>API: value, currency, as_of_date
    end
    alt quote, fresh or cached, kept by storable_current_value()
        Note over API: served as the price columns keep it, a fresh quote cached 2 min or the provider's interval
    else no provider, the provider failed or is paused, or its quote is refused
        API->>DB: latest stored close that reads a number
        DB-->>API: value, source db:last_known
    end
    API->>DB: upsert today's row, fresh provider quotes dated today only
    API-->>Page: results with asset_id, value, currency, as_of_date, source, error, error_code, retry_after
```

## 💹 A provider quote

A provider answer has `source: "provider:<code>"` and is served as the price columns keep it
(`storable_current_value()`, `backend/app/services/assets/price_store.py`):

- in its own form when the history's truncation leaves it unchanged (`101.5` stays `101.5`);
- truncated otherwise, at its 15th significant digit (`65432.1234567890999` → `65432.1234567890`).

Only such a quote is cached, for two minutes, or the provider's interval (`current_min_refresh_seconds`)
(`_asset_current_cache`, `backend/app/services/assets/core.py`, shared with the price sync). A cached one is served the
same way.

## 🚫 A refused quote

A quote no price column can keep is refused: not finite, more than 12 digits before the decimal point, closer to zero
than `1E-100`, or not above 0. A tiny quote such as `1E-13` is kept.

- It is neither served, cached nor written.
- The asset falls back to the database exactly as after a provider failure, with no `error_code`, and the next poll
  asks the provider again.
- The backend logs it once per asset, provider and value:
  [Current Quotes and Today's OHLC](../../../../backend/assets/architecture/current-quotes.md#current-quotes-and-todays-ohlc).

## 🗄️ The database fallback

The fallback is the latest stored close that reads a number, with `source: "db:last_known"`: a close the file holds as
±inf reads as no value and is passed over. An asset with no price at all comes back with `value: null` and an
`error`.

## ⏸️ A paused provider

A paused provider is not called. While the asset's provider is paused after «too many requests», or when it refuses
this call, the answer is the last stored price (`source: "db:last_known"`, still HTTP 200) with
`error_code: "RATE_LIMITED"` and `retry_after`, the seconds until the provider may be called again. With no stored
price, the answer is an `error` and the same two fields.

The pauses are the backend's: [Provider Pauses](../../../../backend/assets/architecture/provider-calls.md#provider-pauses). How the
web app spaces its polls during a pause: [Failures and provider pauses](active-polling.md#backoff).

## ✍️ The write

A provider quote dated today creates or extends today's `PriceHistory` row, with the value served. A database fallback
is never written back. This write is why the frontend treats the call as a portfolio mutation
([Still a write](polling.md#still-a-write)).
