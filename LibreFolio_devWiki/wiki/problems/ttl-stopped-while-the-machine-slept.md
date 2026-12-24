---
title: "A cache's TTL stopped while the machine slept: last night's price in the morning"
category: problem
status: resolved
date: 2026-12-22
tags: [cache, clock, prices, suspend, providers, release-1.5]
related:
  - features/F-061
  - decisions/live-prices-read-in-bulk-per-provider
  - decisions/attempt-limits-by-the-date-in-one-file
  - problems/namedcache-clear-leaves-admission-filter
---

# Problem: a cache's TTL stopped while the machine slept

## Symptom

A computer or a virtual machine suspended in the evening and resumed in the morning could serve the prices of the evening
as fresh: a two-minute entry was still inside its two minutes.

## Root Cause

Durations are normally measured on the **monotonic** clock, because the wall clock can be set back. On Linux
`CLOCK_MONOTONIC` does not advance while the machine is suspended. theine, the cache library, counts its TTL on it, and so
did the stamps of the prices read in groups. For the process the night had not happened.

## Solution

| Where | Now |
|---|---|
| `NamedCache` | each entry also carries the wall-clock instant it expires at; whichever clock gets there first ends it |
| Stamps of the group reads of prices | the wall clock |
| JustETF's live feed | a quote from before a sleep is read again: a gap of more than 60 s between the two clocks is a sleep, since the connection may have died with it |
| Hourly backup clean-up | counts the hours asleep |

## Prevention

Choose the clock by what the duration means:

- **a wait or an age that belongs to people** (a price's age, a lock-out, a clean-up): the wall clock;
- **a pace between two calls of a running process** (`utils/runtime/pacing.py`): the monotonic clock;
- **a TTL**: both, the first to end wins. The wall clock alone would make an entry eternal when it is set back.

## Impact

An old value was shown as current until its entry ended; the stored history was not touched, because only a quote of today is
written as today's price. With a source whose entries last 30 minutes, an instance awake a few minutes a day could show the
same price for days. Commits `290b19d22`, `ee470e5dd`, `0af037ee6`,
`3f03b9614`.

## Source files

| Role | Path |
|------|------|
| The cache | `backend/app/utils/runtime/cache.py` |
| Group reads | `backend/app/services/assets/bulk_current.py` |
| JustETF live feed | `backend/app/services/asset_source_providers/justetf/plugin.py` |
| Backup clean-up | `backend/app/services/platform/scheduler/` |
| Tests | `backend/test_scripts/test_utilities/test_cache_utils.py`, `backend/test_scripts/test_services/test_scheduler_backup_cleanup.py` |
| Developer guide | `mkdocs_src/docs/developer/architecture/settings_cache.md` |
