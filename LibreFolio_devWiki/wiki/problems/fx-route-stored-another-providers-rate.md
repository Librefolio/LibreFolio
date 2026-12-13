---
title: "An FX route could store another route's rate under its own provider"
category: problem
status: resolved
date: 2026-11-17
tags: [backend, fx, sync, providers, data-quality, silent-failure, release-1.4]
related:
  - problems/fx-multi-route-no-fallback
  - problems/fed-boe-fx-rates-wrong-direction-and-series
  - decisions/plugin-settings-groups-readiness-allow-lists
  - features/F-017
  - features/F-018
  - sources/project75-76-fx-and-price-sources-1-4
---

# Problem: two routes of one pair mixed their rates

## Symptom

When a pair has two routes and both providers answer, the first route could save the second route's rate, labelled
with the first route's provider. Found by project 76, lot X1b (17/11/2026), while adding the instance allow-list
`LIBREFOLIO_FX_PROVIDERS_ENABLED`: a route whose provider was switched off still «succeeded».

The red test `test_x1b_two_answering_routes_never_mix_their_rates`: route 1 on a mock provider, route 2 on another
mock that answers twice that rate. Route 1 stored route 2's value under route 1's name.

**The defect shipped in 1.3.0** (`fx/sync.py` at `v1.3.0`, the `leg_rates` key). It did not need the allow-list to
happen.

## Root cause

`sync_pairs_bulk()` runs in three phases ([[problems/fx-multi-route-no-fallback]] added the fallback over routes):
collect the legs of every route, fetch every provider at once, then process the routes in priority order. Phase 2
wrote each observation into `leg_rates[(base, quote, date)]`, **with no provider in the key**. All routes of a pair
are fetched together, so the last answer for the same pair and day overwrote the others. Phase 3 read that dict for
route 1 and found route 2's value.

The same key had two more effects:

- a chain could read a leg that another pair of the same sync had fetched from another provider;
- a route whose provider was absent (an unknown code, or a provider switched off) did not fail: it computed with the
  other routes' rates and stored them under its own name.

## Solution

`f0cbbd916` (tests in `b61d596d7`), merged with project 76's wave X:

- **Legs keyed by provider**: `leg_rates[(base, quote, provider, date)]` (`_collect_leg_rates`).
- **Each route reads only its own legs.** A single step reads its own provider's rates. A chain goes through
  `_route_legs(steps, leg_rates)`, which keeps the legs of the providers its steps name and hands
  `compute_chain_rate` the same `(base, quote, date)` dict as before, so that function and its tests are unchanged.
- **A leg nobody fetches fails the route.** The error reads «Route N: provider not available — EUR-USD(X)», and the
  pair moves to the next route. This covers an unknown code, a provider switched off by the allow-list, and a
  provider that cannot serve the leg.
- **Behaviour change**: a pair whose only route is absent now ends `failed` and stores nothing. Before, it ended
  `partial`, or `ok` with another provider's rates under the absent code.

Found in review: a route with present and missing legs created `Event.wait()` coroutines and never awaited them. The
route now keeps the events and creates the waits only at the `gather`.

## Impact

Since at least 1.3.0, any pair with two working routes could carry the second provider's rates under the first
provider's code, and a chain could mix providers it did not name. The rates were plausible, so nothing flagged them.

## Stored rows are not cleaned

By the project's rule, no repair of saved rows. The upsert rewrites both the rate and its `source`, so the weekly
job heals new days and a manual sync of a range heals that range. The CHANGELOG (Fixed, Exchange rates) says a new
sync of the period rewrites the rows.

## A note on the 120 s wait in the same function

Project 75 (lot L25c, 19/11/2026) checked a premise many of its pages relied on: that a slow provider is cut after
120 s and the sync moves to the next route. It is not so. Phase 2 (`asyncio.gather(*provider_tasks)`) waits for
**every** fetch before phase 3 starts, so the `asyncio.wait_for(..., timeout=120.0)` of phase 3 always finds the leg
events already set. A slow provider makes the **whole** sync slow. The real limits are each request's httpx timeout
and the interface's wait for a manual sync (at least 120 s). This is why every new FX plugin keeps a request budget
([[concepts/central-bank-fx-plugin-rules]]). The developer pages were corrected in `fe937e4b7` and `bbec661a9`.

## Source files

| Role | Path |
|------|------|
| Sync, `_collect_leg_rates`, `_route_legs` | `backend/app/services/fx/sync.py` |
| X1b tests | `backend/test_scripts/test_services/test_providers_enabled.py` |
| Sync developer page | `mkdocs_src/docs/developer/backend/fx/architecture/sync.md` |
| Route configuration developer page | `mkdocs_src/docs/developer/backend/fx/configuration/index.md` |
