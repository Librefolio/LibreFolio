---
title: "Tests that assumed two requests meet in one process were green by chance"
category: problem
status: resolved
date: 2026-12-02
tags: [testing, e2e, api, cache, uvicorn, multiprocess, enrichers, profile]
related:
  - decisions/enricher-reads-realign-sync-and-join
  - problems/test-passed-only-on-leftovers-of-other-tests
  - problems/e2e-python-coverage-lost-above-two-workers
  - entities/asset-profile-enrichers
---

# Problem: an in-memory cache asserted across two uvicorn workers

## Symptom

Project 87, lot B5b (02/12/2026) added two tests that wanted the second read of an asset's enrichers to find the
first one:

- an E2E of «Realign» asserted `read_elsewhere: true`, relying on the cache filled by the read that the asset's
  creation had started;
- an API test sent `ask`, then `refresh`, and asserted `from_cache: true`.

Both were green. Lot B5c found they were green by chance.

## Root cause

The enricher read cache (`enricher_read`) and the reads in flight (`_IN_FLIGHT`) live **in memory, in each server
process**. The shared test backend runs more than one uvicorn worker: the E2E lane printed
`2 uvicorn worker(s) for 3 client(s)`, and the `api` category runs several when `--workers` > 2. The read started by
`POST /assets` ran in the process that answered it; the click on «Realign» could reach the other one, which had
neither the cache entry nor the read in flight. The API test's own docstring already said «`from_cache` is asserted
only on a first read of a fresh ISIN».

## Solution

`f5cb9a722`, `e3f9a4900` (87 B5c):

- The API test checks the **first** read of a fresh ISIN (`from_cache` and `joined` false). A true `joined` stays
  pinned by the route's mapping test; the cache and the join by the service tests, in one process.
- The E2E marks the `refresh` answer itself: `markReadElsewhere` uses `page.route` to fetch the real response and
  return it with every outcome `from_cache: true`. The request stays real; the page's path for «read elsewhere» is
  tested without relying on which worker answers.

## Prevention

- Any per-process state (a TTL cache, an in-flight map, a lock in memory) cannot be asserted across two HTTP requests
  of a lane. Test it in a service test, or give the page the state through the answer.
- The same fact shaped the product: the «one exact outcome for a save and the Realign after it» was dropped because
  two workers cannot see each other's reads ([[decisions/enricher-reads-realign-sync-and-join]]).

## Impact

No user-facing defect. Two green tests would have turned red at random under another worker count, and a future
reader would have looked for a bug in the join.

## Source files

| Role | Path |
|------|------|
| The cache and the join | `backend/app/services/enrichers/refresh.py` |
| The API test | `backend/test_scripts/test_api/test_assets_profile_read.py` |
| The E2E and `markReadElsewhere` | `frontend/e2e/assets/asset-profile-refresh.spec.ts` |
| The shared backend's worker count | `scripts/test_runner/_server.py` |
