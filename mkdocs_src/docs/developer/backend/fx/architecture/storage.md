# 🗃️ Storing Rates

`fx_rates` holds one rate per pair and day, in a single orientation. This page covers how a rate is normalized, which
dates it may carry, the size limits of a write, and the caches a write clears. The rules on the rate's value (digits,
bounds) are in [What the column keeps](../configuration/storable-rates.md).

## 📐 Normalization

Providers return rates against their own base (ECB: `1 EUR = X USD`). Before saving, LibreFolio puts every pair in
alphabetical order: **the base is always alphabetically smaller than the quote** (`CheckConstraint("base < quote")` on
`fx_rates`), and the rate is inverted when the pair arrives the other way round (`normalize_rate_for_storage()`,
`backend/app/services/fx/storage.py`).

| Input | Stored as |
|:------|:----------|
| `EUR/USD` = 1.08 (EUR < USD) | `base='EUR', quote='USD', rate=1.08` |
| `USD/GBP` = 0.78 (USD > GBP) | `base='GBP', quote='USD', rate=1/0.78` |

One row per pair and day is enough: a reader that wants the other direction divides by the rate.

## 📅 The dates a rate may have {: #stored-rate-dates }

A rate keeps to the [last storable date](../../assets/architecture/price-writes.md#stored-date-bounds) of the prices: tomorrow by
the server's calendar (`latest_stored_date()`, `backend/app/utils/date_range_limits.py`). There is no first date:
0001-01-01 is a valid rate date.

- **Manual rates.** `POST /api/v1/fx/currencies/rate` (`upsert_rates_endpoint()`) checks every item's `date` before
  handling any of them. A single date after tomorrow refuses the whole request with a 422 `date_out_of_range`
  (`date_out_of_range_detail()`): `params` `{"max"}`, `items` `{"index", "date"}` (0-based index, at most ten),
  `count` all of them.
- **Nothing of a refused request is written**, not even its valid items. This differs from the endpoint's
  [per-item refusals](../configuration/storable-rates.md#manual-rate-endpoint), which store the other items.
- **Provider sync.** `sync_pairs_bulk()` keeps the dates of the requested range and nothing else
  (`_is_date_within_sync_range()`, `backend/app/services/fx/sync.py`). A provider's rate dated before 1900 inside the
  range, `start: "min"` included, is kept like any other. The range ends on the requested day, today at the latest.

## 📦 Write limits and chunks {: #rate-write-limits }

`POST` and `DELETE /api/v1/fx/currencies/rate` take at most `MAX_BULK_WRITE_ITEMS` (10,000) rates or deletions; more
get a 422 `bulk_too_many_items` before any write. The FX page saves a CSV import in one request, and daily rates of a
pair since 1999 are about 7,000 rows.

The statements behind these writes hold one `OR` term per rate or deletion, and SQLite refuses an `OR` of about a
thousand terms. They run in chunks of `OR_TERMS_PER_QUERY` (500, `backend/app/utils/sql_chunks.py`, the same value as
`FX_PAIRS_PER_QUERY`), all in one transaction:

- the read of the stored rates and the `INSERT … ON CONFLICT` of `upsert_rates_bulk()`;
- the read of the matching rates of `delete_rates_bulk()`. Each deletion then takes its rates by bisection over its
  pair's sorted dates, not by a scan;
- the read of the stored rates a provider sync compares with (`_stored_rates()` in `sync.py`).

An error answers with a fixed message, never the database's, and is logged.

## 🧹 Rate writes clear the portfolio caches {: #portfolio-cache-invalidation }

Every write that changes stored rates drops the two portfolio cache layers, `portfolio_layer2` and `portfolio_blob`,
through `clear_cache()`, so the next report recomputes with the new rates:

| Write | Function | Clears when |
|-------|----------|-------------|
| Provider sync (`POST /api/v1/fx/currencies/sync`, scheduler) | `sync_pairs_bulk()` | At least one rate point changed |
| Manual rates (`POST /api/v1/fx/currencies/rate`) | `upsert_rates_bulk()` | After the commit (any non-empty batch) |
| Rate deletion by date range (`DELETE /api/v1/fx/currencies/rate`) | `delete_rates_bulk()` | At least one row was deleted |

??? info "A `delete_all` deletion clears no cache"

    A deletion item with `delete_all: true` is deleted by the handler itself (`delete_rates_endpoint()` in
    `backend/app/api/v1/fx/currencies.py`), not by `delete_rates_bulk()`, and calls no `clear_cache()`. The cached
    reports then expire on their TTL or on the FX fingerprint below.

Both layers also key their entries on an FX fingerprint of the scope (`compute_portfolio_fx_cache_identity()` in
`backend/app/services/financial_math/portfolio/engine.py`); the explicit clear drops entries at once instead of
leaving them to their TTL. See [Cache Registry & Admin Endpoints](../../../architecture/settings_cache.md) for the
caches themselves.

## 🔗 Related

- 🧮 **[What the column keeps](../configuration/storable-rates.md)** — the value limits of a stored rate
- 🔄 **[Chain dates, writes and counters](../configuration/auto-sync.md#chain-dates-writes-and-counters)** — the
  upsert of a sync
