---
title: "Per-plugin call counters: five calendar windows, one atomic SQLite statement, limits declared by the core"
category: decision
status: resolved
date: 2026-11-17
tags: [backend, providers, plugins, rate-limit, sqlite, settings, managed, release-1.4]
related:
  - decisions/live-prices-read-in-bulk-per-provider
  - decisions/plugin-settings-groups-readiness-allow-lists
  - decisions/coingecko-price-source-choices
  - concepts/central-bank-fx-plugin-rules
  - features/F-060
  - sources/project75-76-fx-and-price-sources-1-4
---

# Decision: count every call to an outside service, and let the administrator cap it

## Context

CoinGecko's Demo plan gives 10 000 calls a month and 100 a minute, and its `/key` endpoint, which reports usage, is
only for paid plans. So LibreFolio has to count by itself. The developer widened the need (16/11/2026): a counter
**for every plugin that calls an outside service** — price providers, FX providers and later the enrichers — with a
limit per window that an administrator can set.

## Decision

### Five windows aligned to the calendar, in UTC

Minute (`hh:mm:00`), hour (`hh:00`), day (00:00), ISO week (Monday 00:00), month (day 1, 00:00). Each window keeps two
numbers: `<window>_since` (epoch seconds of the window's start) and `<window>_count`.

Why aligned and not sliding: with two numbers per window the count is exact and updates in one statement; «the last 60
minutes» would need the list of calls, or an approximation. The price is accepted: at a window's edge up to twice the
limit can pass in a short time. CoinGecko's own month may restart on another day; the page says the counter restarts
on the 1st, UTC.

### One row per owner, one statement per call

Table `plugin_call_counters` (in the release migration `006_release_1_4_0_schema.py`), one row per `(family,
plugin_code)`. A shared group that holds one account's credits counts on **its own row** (`family="group"`): the
CoinGecko price provider and the CoinGecko enricher spend the same row.

`count_and_check()` runs one `INSERT … ON CONFLICT … DO UPDATE … WHERE … RETURNING`:

- in SQLite's `SET`, every right-hand column is the **old** value, so a window whose `since` is older than now's
  restarts at 1, and `since` never moves back (`MAX`);
- the `WHERE` holds the limits: when one is full, nothing is written and nothing is returned. **The call does not
  leave and is not counted.** Only then a `SELECT` reads which window is full and when it ends;
- SQLite runs a statement whole under the file's write lock, so the count is exact across uvicorn workers and
  processes that share the database. No lock of our own.

Rules around it:

- **+1 before the call leaves**, failed or not; a bulk call is one call. What is counted is calls through the core's
  boundary, not HTTP requests (Yahoo's `.info` makes two; CoinGecko one per call).
- **Counted at the core's boundaries, plugins do nothing**: `call_provider()` for assets, `call_fx_provider()` for FX,
  the enricher boundary (K1).
- **A counter never stops a price.** The statement uses its own short connection, separate from the caller's session,
  with `busy_timeout` 2 s (`COUNTER_BUSY_TIMEOUT_MS`) instead of the app's 30 s. If it fails, the call goes anyway,
  uncounted, and a warning is written at most once a minute per plugin. Why 2 s: in WAL a normal write holds the lock
  for milliseconds; a caller that kept a write open across a provider call would make every count wait the whole
  timeout. The real rule is that **no caller holds a write transaction open while it calls a provider**; the 2 s are
  the safety net.
- **Reading never writes.** The settings page reads the row; a window older than now's shows 0.

### Limits are settings, declared by the core

Five optional system integers, `call_limit_minute` … `call_limit_month`. Empty means no limit; 0 stops the plugin. The
**core** adds them (`plugin_settings/call_limits.py`) to every plugin with `calls_external_service = True` (the
default for asset, FX and enricher plugins) that reads no credit-sharing group, and to every group with
`shares_credits`. Plugins without network (scheduled investment, MANUAL, the mocks) declare `False` and are not
counted. The fields live in `plugin_system_settings` like any other and are locked by their variable, for example
`LIBREFOLIO_PLUGIN_ASSET_YFINANCE_CALL_LIMIT_DAY`.

### A full window is a «too many requests» refusal

The boundary raises `AssetCallLimitError` or `FXCallLimitError`, children of each family's rate-limited error with the
same `error_code="RATE_LIMITED"`, and `details = {"reason": "call_limit", "window": …, "limit": …}`. So everything
already built for a 429 works unchanged: the provider's pause, the scheduler counting the asset as postponed, the
fallback to the last stored price, the «too many requests» window of the pages, the next FX route.

The pause after a full window (U2b, decided 17/11/2026) differs from a 429's:

- it lasts **exactly until the full window ends** (at most 24 h), with no 60 s base and no doubling: we know when our
  window restarts, while a source's 429 tells us nothing;
- it does not count in the refusal streak that doubles the pause;
- **raising the limit lifts it**: the settings fingerprint (which includes the `call_limit_*` fields) is part of the
  pause key, so a new limit makes the old pause invalid in every process. A source's 429 pause is never lifted by a
  save.

### Managed hosting

In the managed profile the provider's settings are hidden, but **usage is not a setting**: the «Calls» block stays
visible, read-only, to the customer's administrator, with the counts and **without the limit values**; a full window
says when calls resume, without the number. A limit variable with an invalid value makes the provider «not
configured» (`invalid_locked_setting`), and the message names the variable to an administrator outside managed;
in managed, everyone reads «… is not available on this instance: its configuration is managed by the service
provider. Contact support.»

## Consequences

- Settings › Plugins shows a «Calls» block on every card of a plugin that calls out (also in «Configure» of the asset
  dialog): minute, hour, day, week, month, with their limits.
- Cost per call: one row of ~100 bytes and a WAL commit, estimated at 1–5 ms on an SSD and more on an SD card (not
  measured).
- Not done: reading CoinGecko's own usage (`/key`, paid plans only; U6 answered «not for now»), and counting exact HTTP
  requests declared by the plugin.

## Source files

| Role | Path |
|------|------|
| Counter, atomic statement | `backend/app/services/platform/call_counter.py` |
| Limit fields declared by the core | `backend/app/services/plugin_settings/call_limits.py` |
| Pauses (limit pause, 429 pause) | `backend/app/services/platform/provider_cooldown.py` |
| Asset boundary | `backend/app/services/assets/core.py` |
| FX boundary | `backend/app/services/fx/runtime.py` |
| Migration step | `backend/alembic/versions/006_release_1_4_0_schema.py` |
| «Calls» block | `frontend/src/lib/features/plugin-settings/PluginCallUsage.svelte` |
| Counter tests | `backend/test_scripts/test_services/test_call_counter.py` |
| Plugin settings runtime page | `mkdocs_src/docs/developer/architecture/patterns/plugin_settings/runtime.md` |
