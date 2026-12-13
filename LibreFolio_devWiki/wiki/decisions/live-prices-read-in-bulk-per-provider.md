---
title: "Live prices read in bulk, one call per provider group; a live quote never replaces a past close"
category: decision
status: resolved
date: 2026-11-16
tags: [backend, assets, prices, providers, cache, yahoo, coingecko, rate-limit, release-1.4]
related:
  - concepts/prices-current-side-effect
  - concepts/daily-point-policy
  - features/F-061
  - decisions/coingecko-price-source-choices
  - decisions/plugin-call-counters-calendar-windows
  - problems/provider-event-dated-today-not-synced
  - sources/project75-76-fx-and-price-sources-1-4
---

# Decision: live prices in bulk, per provider

## Context

Five readers ask for an asset's current price: the scheduler (every 10 minutes, every active asset), the asset list
and the Dashboard (every 60 s while used), an asset's page (every 30 s), and the history refresh (twice a day, which
also reads today's value). Until 1.3 each asset was one provider call, with a cache of two minutes. Yahoo's `.info`
costs two requests per asset (quoteSummary and `v7/finance/quote`), so twenty Yahoo assets cost hundreds of requests an
hour, and a «too many requests» refusal paused the whole provider.

CoinGecko (project 76) made it a hard requirement: its free Demo plan has 10 000 calls a month. Priced one asset at a
time every two minutes, a normal crypto portfolio cannot stay inside it. The developer's answer (D1 and D1-bis,
16/11/2026): a bulk hook in the core **for every provider whose source allows it**, as its own lot before the CoinGecko
plugin, plus a minimum refresh interval per provider.

## Decision

### 1. An optional bulk hook on the asset provider base

`AssetSourceProvider` gains `supports_bulk_current` (default `False`), `bulk_current_max_items` (default 100) and
`get_current_values_bulk(items)`, which answers a dict key → `FACurrentValue` or `AssetSourceError`; a missing key means
no answer. The registry refuses at import a provider that says `True` without overriding the method. A provider without
bulk keeps the per-asset path exactly as before, one `call_provider()` per asset with its own pause scope: the base's
default is **not** a loop of single reads inside one call, because that would lose the per-site pauses of the CSS
scraper and the per-asset timeouts.

Who reads in bulk today: CoinGecko (`/simple/price`, 100 ids per request), Yahoo (the `v7/finance/quote` list, 50
symbols per request) and the test mock. justETF, Borsa Italiana and the CSS scraper stay per asset.

### 2. A group expires as one

The core groups by provider, settings fingerprint (`settings_cache_part`) and pause scope: what one call can serve.
When any asset of a group must be read, the call covers **every active asset assigned to that provider, plus the ones
asked**. Every answer fills the per-asset cache, so the other readers find it, and the whole group expires together:
one call per group per expiry, not one per set of assets.

A per-asset cache entry alone cannot say «read, and nothing came back» (an omitted id, a quote the price columns cannot
keep, an error of that asset). So each read leaves a **stamp per group** (`_Stamp`: `expires_at`, `members`, and
`without`, the members the read left without a quote). Until it expires, a key in `without` is served from the
database without a call; any other key with no cached quote (outside the members, or whose quote left the cache, for
example after an administrator cleared the caches) reads the group again.
A failed read leaves a short stamp (`SHORT_STAMP_SECONDS`); a refusal for too many requests leaves none, because the
provider's pause decides.

**Single-flight:** one `asyncio.Lock` per group, the stamp checked again inside it, so the scheduler and a page that
find the same group expired make one call. Only the read and the cache fill run under the lock.

**Only what was asked is written.** Assets read but not asked go to the cache only, never to today's row of
`price_history`; the scheduler writes them when it asks, within 10 minutes. (The current-price path still writes
today's row for what was asked: [[concepts/prices-current-side-effect]].)

**Per process, by design.** Stamps, locks and caches live in each uvicorn worker. The Docker image runs one worker and
the scheduler runs in one process at a time; with N workers only the reads the pages drive multiply. The counters of
[[decisions/plugin-call-counters-calendar-windows]] live in the database and hold for the whole instance. A shared
stamp in the database is an idea for later.

### 3. Yahoo through an internal of yfinance, with a switch

yfinance does not expose the quote list. `.info` calls it internally through `YfData().get_raw_json`. The Yahoo
plugin calls that same internal for `/v7/finance/quote?symbols=A,B,…`. `supports_bulk_current = _bulk_quote_available()`
checks at import that the internal is there: if a yfinance release moves it, the provider declares no bulk and the core
goes back to one `.info` per asset, instead of failing. A test on a recorded answer pins the mapping, and one external
check exercises the real path.

### 4. A longer freshness per provider

A provider may declare `current_min_refresh_seconds`. The core reads it only on the configured instance, keeps a
current value that long, and accepts only a number of at least two minutes (`CURRENT_CACHE_DEFAULT_SECONDS`, 120);
anything else is logged once and two minutes apply. CoinGecko turns it into a system setting, «Price refresh», from
10 to 240 minutes, default 30.

### 5. The midnight rule: a live quote never replaces a past day's close

With a long interval a cached quote can carry yesterday's date: read at 23:55 UTC, served at 00:10. Before, the
refresh put the current value as the close of its `as_of_date` and **replaced** the history point of that day, for
every provider. With 30 minutes it did no harm; with 60 or more, a stale 23:55 quote replaced the true close of
yesterday until the next history round.

Rule (C3b, `8cc83c962`, all providers, bulk and per asset): **a current value dated before today never replaces a
past day's close; it only adds the day when it is missing**, both in the round's history and in the database (the
resume case). For past days the provider's history decides; the live quote decides only today.

A side effect, better than before: outside market hours Yahoo dates its quote on the last trading day, which used to
replace that day's history point with a close-only point. Now the history point stays, with its full candle (open,
high, low). The CSS scraper always dates today, so the rule does not touch it.

## Consequences

- The history refresh reads today's value through the same group, so a round of 20 assets costs at most one current
  call per provider. When that read is refused, that round's history waits for the next one.
- Estimate from the plan, not a measure: 20 Yahoo assets with the instance always on and pages used an hour a day go
  from about 100 000 calls a month to about 5 000 requests. The CHANGELOG states it as «a few dozen requests an hour
  instead of hundreds».
- A failed bulk call leaves every asset of the provider without a fresh price: each one falls back to its last stored
  price, as when a provider is down.

## Source files

| Role | Path |
|------|------|
| The hook on the base | `backend/app/services/assets/base.py` |
| Groups, stamps, single-flight | `backend/app/services/assets/bulk_current.py` |
| Cache TTL per provider | `backend/app/services/assets/core.py` |
| The midnight rule | `backend/app/services/assets/refresh.py` |
| Yahoo, v7 quote list | `backend/app/services/asset_source_providers/yahoo_finance/plugin.py` |
| CoinGecko, `/simple/price` | `backend/app/services/asset_source_providers/coingecko/plugin.py` |
| Tests | `backend/test_scripts/test_services/test_bulk_current_values.py`, `backend/test_scripts/test_services/test_current_prices_bulk.py`, `backend/test_scripts/test_services/test_yahoo_finance_bulk.py` |
| Developer page | `mkdocs_src/docs/developer/backend/assets/architecture/current-quotes.md` |
| Plugin guide, calls | `mkdocs_src/docs/developer/architecture/patterns/asset_plugin_guide/calls.md` |
