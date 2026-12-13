# 🔄 Data Flow: Sync Pipeline

When the user or the scheduler starts a sync, `AssetSourceManager.bulk_refresh_prices()` (`refresh.py`) runs three
phases. Only the first and the last touch the database.

```mermaid
graph TD
    API["POST /assets/prices/sync"] --> Manager["AssetSourceManager.bulk_refresh_prices()"]

    subgraph "Phase 1 — PREPARE"
        Manager --> Prepare["refresh._prepare_refresh_items"]
        Prepare --> DB1[("Caller AsyncSession<br/>(read-only)")]
        Prepare --> Registry["AssetProviderRegistry"]
    end

    subgraph "Phase 2 — FETCH (parallel)"
        Prepare --> Fetch["refresh._fetch_refresh_items<br/>(no database access)"]
        Fetch --> Thread["core._run_provider_in_thread"]
        Thread --> P1["Provider A"]
        Thread --> P2["Provider B"]
    end

    subgraph "Phase 3 — PERSIST"
        Fetch --> Persist["refresh._persist_refresh_items"]
        Persist --> Store["price_store / event_store operations"]
        Store --> DB2[("One AsyncSession<br/>per asset")]
    end

    Persist -- "FARefreshResult per asset" --> API

    style P1 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style P2 fill:#e3f2fd,color:#1b1b1b,stroke:#1565c0
    style DB1 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
    style DB2 fill:#f3e5f5,color:#1b1b1b,stroke:#7b1fa2
```

1. **PREPARE** reads with the caller's `AsyncSession`, and only reads. It resolves assets, assignments, provider
   instances, validated parameters and `resume` dates into immutable prepared records. No provider I/O, no writes.
2. **FETCH** has no database session. It uses an `asyncio.Semaphore`, the core history and current caches, and
   `core._run_provider_in_thread()` for the provider calls. Prices and best-effort provider events stay in memory.
3. **PERSIST** opens one `AsyncSession` per asset. It compares the fetched points with the stored rows, then hands the
   writes to `price_store.py` ([Price Writes](price-writes.md)) and `event_store.py`.

Each item ends with a `SyncStatus` (`backend/app/schemas/refresh.py`): `ok`, `partial`, `failed` or `skipped`.

## 📅 Today's point

When the range reaches today, FETCH asks the provider's history only up to yesterday. It then calls
`get_current_value()` and adds the value as the close of its `as_of_date` (today when the provider gives none). PERSIST
stores it with the rest.

- **The midnight rule.** The current value replaces a history point only when dated today. A value dated before today
  (read before midnight and cached for the provider's interval) never replaces a past close, from the round's history
  or from the database; it only adds a missing day.
- **Providers without history** (`supports_history = False`, such as the CSS Scraper) build their series one sync at a
  time, one point a day. Outside syncs, the [current-quote write-back](current-quotes.md#current-quotes-and-todays-ohlc)
  stores the same day's point.

## 📦 Providers that read in bulk

A provider that [reads in bulk](current-quotes.md#bulk-current-reads) gets no `get_current_value()` call per asset.
PREPARE also plans, with its session, one bulk read for the group of items whose range reaches today; FETCH runs it
before the items. Each item then takes from that read its quote, its «too many requests» refusal, or the reason the
price columns refused the quote.

The read is the live read's: within its stamp a refresh makes no call, and a refresh of one asset reads the whole group.
When that read is refused for too many requests, the pause also holds the history, so the history is not asked. The
item is `failed` with `RATE_LIMITED`, nothing is stored, and the next round after the pause stores it: a delay, never a
wrong value.

## 🗃️ The history cache {: #history-cache-walk }

Before asking a provider's history from a dated start, FETCH reads the core history cache
(`core._asset_history_cache`). It asks from the first day the cached entry misses between the start and `history_end`
(the last day asked as a price: yesterday when the range reaches today), and skips the call when nothing is missing.

The walk looking for missing days covers at most `RANGE_SPAN_LIMIT_DAYS` (100 years) before `history_end`
(`range_span_floor()`). An older start counts as missing, so the provider is still asked from it.

## 💾 Commits in bounded chunks

A refresh is **not** one atomic transaction:

- `bulk_upsert_prices()` commits chunks of `PRICE_UPSERT_CHUNK_SIZE = 1000` points;
- event upserts update rows in place and commit their own chunks of the same size;
- `last_fetch_at` is committed separately afterwards.

This bounds the SQLite writer-lock windows and keeps partial results truthful when one step fails. Provider events are
scoped by `provider_assignment_id`, so manual events are never replaced.

## 🚫 Provider days set aside {: #discarded-provider-days }

`FAPricePoint`, the model of a provider's history, checks no sign: the refresh decides about a provider's day. Before
the change count and the upsert, PERSIST (`_persist_refresh_item()`) sets aside the points LibreFolio does not keep:

| The point | Error in the item |
|---|---|
| In another currency than the asset's | *N points discarded: currency mismatch (got …, expected …)* |
| A close of 0 or less, or a negative open, high, low or volume (`_sign_issue()`) | *N points discarded: a close not above 0 or a negative open, high, low or volume (…)* |

- **Kept**: a zero open or volume is a value. A value that is not a finite number goes to
  `_unstorable_provider_point()` ([Price Writes](price-writes.md#values-no-column-keeps)).
- **Named**: each day with its ISO date and the fields at fault, `2026-01-02 (volume=-10)`, the first five then
  *(+ N more)*. A warning *Provider prices discarded: …* logs `asset_id`, `provider`, the first five `days` and the
  `count`.
- **Status**: with other points left the item is `partial`, its first error as `message`. With every point discarded
  it is `failed`, `points_fetched` 0, nothing written. `points_fetched` counts only the points kept.

The kept points reach the upsert through `FAUpsert.model_construct()`, not validated again: they are filtered
`FAPricePoint`s already, and validating a 45,000-point history would cost about 0.23 s of the event loop.

!!! example "A history with one bad day"

    A provider sends 250 days; one has `volume=-10`. The item is `partial`: 249 days are written,
    `points_fetched` is 249, and the error names `2026-01-02 (volume=-10)`.

### 🔢 What the sync counts

The change count (`_count_actual_price_changes()`) and its fallback take only the points the upsert will write
(`kept_items` in `_persist_refresh_item()`): those `_unstorable_provider_point()` accepts, dated no later than the
[last storable date](price-writes.md#stored-date-bounds). A skipped date is neither counted in `inserted_count` /
`updated_count` nor listed in `changed_points`, so the asset chart never draws a point the database did not get.
`points_fetched` still counts it.

## 💹 Today's value refused

The current value a refresh adds for today goes, in FETCH and before the shared cache, through the check of the
[live price](current-quotes.md#the-quote-check), `storable_current_value()`. A value no price column can keep, or one
of 0 or less, is neither cached nor added as a point; the result names it (`unstorable_quote_reason()`):

*Current price 1E+60 not saved: a price is above 0, keeps at most 12 digits before the decimal point, and is never 0
once cut to 12 decimal places*

- With other points, the item is `partial`; the reason follows the errors of the discarded days, and the first error is
  its `message`.
- With no other point (a provider without history, such as the CSS Scraper), the item is `failed`, that reason its one
  error.
- The refusal is logged once. A kept value is cached as stored, so the live price then comes from the cache already
  truncated.

## 📉 A source with no early prices {: #history-starts }

A source may have no prices before some day: CoinGecko's Demo plan answers the last 365 days only. Its
`get_history_value()` says so in `FAHistoricalData.history_starts`, the first day it has prices for.

- The refresh copies that day into `FARefreshResult.history_starts` **only when the range asked started earlier**,
  `"min"` included (a `resume` of an asset with no price yet). Otherwise it stays `null`.
- It is not an error: the prices decide the status. A range wholly before that day brings nothing, is `failed`, and
  still carries it.
- The interface adds one translated line to the sync row and toasts (`prices.sync.historyStarts`). The earlier days are
  loaded by hand, with *Import CSV* in the asset's price editor.

## 🕛 Dates on the Exchange's Own Day {: #exchange-timezone }

A provider dates each price point and event on its session's day at the exchange, not on the UTC date of a timestamp
([Asset Plugin Guide](../../../architecture/patterns/asset_plugin_guide/index.md)). The refresh stores the dates as
given: no schema field or column holds an exchange timezone.

The Yahoo plugin (`yahoo_finance/plugin.py`):

- **History**: yfinance stamps a daily bar, a dividend and a split at midnight in the exchange's timezone, so
  `_normalize_yahoo_date()` takes the index value's own date.
- **Current value**: `as_of_date` is `regularMarketTime` read in the timezone of `info["exchangeTimezoneName"]`; UTC
  when Yahoo gives none or the server does not know it; the server's today without `regularMarketTime`.

**Unknown timezone.** `_exchange_zone()` gives the name's `ZoneInfo`, or `None`. The server reads the system timezone
database, or the PyPI `tzdata` package outside Docker (a dependency in the `Pipfile`; the
[Docker image](../../../architecture/overview/docker.md#docker-image) installs the system one). For a name neither knows, the
current value is dated in UTC: the day before for the part of a session before UTC midnight (Sydney, Auckland).

- For an Area/Location name (`Europe/Rome`) the plugin logs once per name and process *Exchange timezone unknown to this
  server's timezone database: the current value is dated in UTC*, with `timezone`.
- A fixed offset or a name without an area is not logged.

Tests: the `test_z33_*` tests of `test_yahoo_finance_errors.py` (each bar and event on its exchange day, the current
value in the exchange's timezone, the warning once per name, never for a name without an area).

??? info "Rows saved by an earlier version"

    An earlier version dated Yahoo rows on their UTC date: for an exchange east of UTC (Milan all year, London in summer
    time, Tokyo) they are a day early. No migration re-dates them; a sync writes each session day it fetches on its own
    day, and the scheduler's [history sync](../../scheduler/jobs.md#history-sync) fetches its **Lookback horizon** (14
    days by default).

    - **Prices**: older rows stay a day early. A day without a session before a session (a Sunday, a holiday) keeps the
      next session's close.
    - **Events**: a dividend or split fetched again is stored twice, a day apart, since the upsert keeps a stored event
      the provider stops returning ([Dedup Strategy](../events/storage.md#dedup-strategy)). A split counts only through the
      `ADJUSTMENT` rows linked to it, so the new one changes no figure unless the user links it too.
    - **Remedy**: delete both events, then sync their dates again; an event linked to a transaction is deleted only once
      unlinked (`EVENT_IN_USE`). A clean price history takes the [market-data wipe](../events/currency_change.md#market-data-wipe) (what
      a currency `PATCH /api/v1/assets` performs), then a sync of the whole history. The wipe also deletes the non-`SPLIT`
      events, manual ones included, unlinking their transactions; it is never refused.

## 🔗 Related

- ✍️ [Price Writes](price-writes.md) — what the upsert checks and writes
- ⏸️ [Provider Pauses](provider-calls.md#provider-pauses) — the `RATE_LIMITED` results of a sync
