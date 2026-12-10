# 🔄 Auto-Sync

`POST /api/v1/fx/currencies/sync` and the scheduler's history-sync job both run `sync_pairs_bulk()`
(`backend/app/services/fx/sync.py`). This page covers how it walks the routes, which dates a chain produces, what it
writes and counts, and the status of each pair. Who starts a sync, and the lock that keeps one sync per pair, are in
[Syncing rates](../architecture/sync.md).

## 🔄 The steps of a sync

1. Read `fx_conversion_routes` for the requested pairs and their routes.
2. **1-step routes**: group the target currencies by provider and fetch them in batch.
3. **Multi-step (chain) routes**: fetch each leg's rates from its provider, then multiply the leg rates into the
   derived rate.
4. **A route fails**: try the pair's next route by priority.
5. **Save** to `fx_rates`. A chain-derived rate is stored with `source = "CHAIN:provider1+provider2"`.

The legs of every route of a pair are fetched in the same pass, so a fallback route is not delayed. A pair that no
single provider covers gets its rates through a chain, and an outage of one provider falls back to the next route.

## 📅 Chain dates, writes and counters {: #chain-dates-writes-and-counters }

- **Strict date matching.** `compute_chain_rate()` (`backend/app/services/fx/conversion.py`) produces a chain rate for
  a date only when every leg has a rate on that exact date; a missing leg skips the date. A chain through a sparse
  series has rates only on the dates that series publishes.
- **An unusable leg is a missing leg.** A leg that is present but one `storable_fx_rate()` refuses, or at most 0,
  counts as missing: a chain never divides by zero, nor yields an infinite or absurd rate
  ([What the column keeps](storable-rates.md)).
- **Each route reads its own provider.** The legs are kept per provider (`leg_rates` keyed
  `(base, quote, provider, date)`): the routes of a pair are fetched at once, and a route computes and stores only the
  rates of the providers its steps name, under their name.
- **Upsert, the provider wins.** Rates are written with `INSERT … ON CONFLICT (date, base, quote) DO UPDATE`, which
  replaces `rate`, `source` and `fetched_at`. A synced date overwrites whatever was stored, a rate entered by hand
  through `POST /api/v1/fx/currencies/rate` included (`upsert_rates_bulk()`, the same upsert).
- **Dates.** Dates outside the requested range are not written. A date before 1900-01-01 inside it is, whatever the
  start, `"min"` included ([The dates a rate may have](../architecture/storage.md#stored-rate-dates)).

!!! warning "A sync overwrites rates entered by hand"

    A manual rate on a date the provider also publishes is replaced at the next sync of the pair, with the provider's
    rate and `source`.

### 🔢 Counters

- `points_fetched` counts the rates computed for the pair in the range, the skipped ones left out.
- `points_changed` counts the new dates plus the dates whose value changed, compared at storage precision
  (`_count_actual_changes()`, which reads the stored rate through `storable_fx_rate()`).
- A stored rate the column cannot keep (an infinite one, `1e60`, 0, left by an older release) compares as a change,
  and the upsert overwrites it. The unwired `ensure_rates_multi_source()` compares the same way.

### 🫙 Empty is not a failure {: #empty-is-not-a-failure }

The next route is tried only when the current one fails:

- a leg fails;
- a leg has no provider to fetch it (*Route N: provider not available — …*): a code no provider has, or a provider
  the allow-list `LIBREFOLIO_FX_PROVIDERS_ENABLED` switches off;
- its wait for the legs times out (120 s);
- its computation raises.

A rate the column cannot keep does none of these. A route that answers with no rate in the range ends the pair as
`partial`, and the next route is not tried.

- A single-step route whose every rate in the range was skipped says so in its `message`: *Provider P returned no
  rate the database can keep for B/Q in start–end:* followed by the limits.
- A chain keeps its *Chain … produced no complete rates* message, and the warning names the dates
  ([skipped rates](storable-rates.md#provider-rates-skipped)).

## 🚦 Pair status

| Status | When |
|:-------|:-----|
| `ok` | The route produced at least one rate in the range |
| `partial` | The route answered but produced no rate in the range, or none the column can keep; `message` and `detail` (per leg: `dates_available`, `error`) say why |
| `skipped` | Every route of the pair is `MANUAL` |
| `failed` | The pair has no route, or every route failed; `errors` lists the failure of each route |

A pair that ended `failed` or `partial` while one of its routes uses a provider that refused or was paused also
carries `error_code` and `retry_after` ([Paused providers](paused-providers.md#pair-result)).

## ⏰ The scheduler

The scheduler's history-sync job (`run_history_sync()`, `backend/app/services/platform/scheduler/jobs.py`) collects
every pair with at least one route without a `MANUAL` step, and calls `sync_pairs_bulk()` once for all the free pairs
(a pair already syncing is skipped and logged), up to today.

Each pair starts at today minus `scheduler_history_sync_horizon_days` (default 14), or earlier when its last saved rate
is older: the day after it, at most `HISTORY_CATCH_UP_MAX_DAYS` (365) back. The call starts at the earliest of these
days. A pair with no saved rate starts at the horizon: fetching a whole history stays a manual sync (see
[History Sync](../../scheduler/jobs.md#history-sync)).

!!! example "A server off for a month"

    The horizon is 14 days. EUR/USD's last rate is 40 days old, GBP/USD's 3 days old. EUR/USD starts 39 days back,
    GBP/USD 14 days back, and one call fetches both from 39 days back to today.
