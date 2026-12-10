---
title: "FX route search: the shortest routes plus the next length, in a Web Worker, 200 per group"
category: decision
status: resolved
date: 2026-11-19
tags: [frontend, fx, routes, currency-graph, performance, web-worker, release-1.4]
related:
  - features/F-020
  - features/F-016
  - concepts/central-bank-fx-plugin-rules
  - decisions/plugin-settings-groups-readiness-allow-lists
  - sources/project75-76-fx-and-price-sources-1-4
---

# Decision: how many chains the route window of a currency pair offers

## Context

The route window of a pair (`FxProviderSelect`) lists the ways to convert one currency into another: direct routes
from one provider, and chains through other currencies. `findAllPaths()` in `currencyGraph.ts` walked every simple
path up to 4 steps, with a provider used at most twice, and the window drew them all.

That was fine with four central banks. Project 75 added twenty, two of them (BDI, BCB) with ~150 currencies each in
one step to EUR or USD. The developer asked to measure before merging the first wide provider (D12).

| When | Catalogue | Worst pair measured | Chains | Time of the search |
|------|-----------|---------------------|--------|--------------------|
| L2, 16/11 | 1.3 (four banks) | CHF→NOK | 2 356 | 2–6 ms |
| L2, 16/11 | after wave 1 | NOK→USD | 37 590 (by length 3 / 86 / 1 746 / 35 755) | 67 ms |
| L20, 19/11 | after wave 2 | EUR→USD | 201 625 (97 % of 4 steps) | 138–175 ms |

The time did not come from the chains found but from the exploration: a pair with one chain cost 132 ms. And in a
real browser, after wave 1, drawing the 4-step group of NOK→USD **crashed the tab**.

## Options considered

The first threshold (L2: < 50 ms and < 500 chains per pair) was already passed by the 1.3 catalogue without any
harm: the real limit is how many chains the window draws, not how many exist. After wave 2 the question went to the
developer as Q6 (19/11/2026), with the numbers:

- **(A)** accept: ruled out by the extrapolation from L2b, about 2.9 s and 270 MB at the first open of EUR→USD;
- **(B)** depth 4 only when depth 3 has no chain (EUR→USD: 6 460 chains, 4.5 ms). Recommended by the FX consultant: a
  4-step chain has four conversions, four rounding errors, and needs a value **on the same date** on four legs of up
  to four calendars, so it has fewer good days;
- **(C)** depth 3 always;
- **(D)** a Web Worker: the same result and the same memory, off the main thread.

The developer chose **neither B nor C but a new rule, plus D**: find the first length with at least one chain, and
search **up to the next length that has chains**. Direct routes → up to 2 steps; first at 2 → up to 3; first at 3 →
up to 4. A gap (direct routes, none at 2) jumps to the first full length after it. Never beyond 4
(`ROUTE_DEPTH_CAP`, confirmed on 20/11). And the search runs in a worker in every case.

## Decision

Three layers, each with its own reason:

1. **Same result, cheaper** (L2b, `aab03e2b1`). `findAllPaths()` prunes a branch when `steps + 1 + distance(neighbour,
   target) > maxDepth`, with distances from one BFS from the target (`distancesTo`). The distance ignores the
   simple-path and two-uses rules, so it is a lower bound and never drops a valid chain. A test compares the pruned
   search with the old one (`findAllPathsUnpruned`, kept in the test only): same chains, same order. The window keeps
   its routes in `$state.raw` (a deep proxy over ~37 000 routes cost seconds) and builds each route's search text
   only at the first search. NOK→USD went from 67 to 19 ms.
2. **At most 200 chains drawn per group** (b1, the developer's only exception to «no UI change», `6ad89457f`). Each
   group (2 steps, 3 steps…) draws its first 200 in today's order, with «Show more (n hidden)»; the text search still
   looks through all of them.
3. **The depth rule and a worker** (L20b, `d545bacec`). `routeSearchDepth()` reads the levels with
   `hasChainOfLength()`, which stops at the first chain found, so asking whether a level exists never costs that
   level's chains. `findRoutePaths()` then returns every chain of the full graph up to that depth. The search always
   runs in a Web Worker (`currencyRoutes.worker.ts`, a `WorkerPool` of one in `currencyRoutesPool.ts`): it is on the
   client anyway, so it should never block the page.

Details that matter:

- **Levels are read on the configured providers.** A pair whose only short chains go through a provider still «to
  configure» keeps its longer usable chains (consultant 75 on Q6). If the configured providers join the pair by no
  chain at all, the levels come from the full graph, so the routes to configure are still offered.
- **The worker keeps no state.** Each task receives the providers as plain data and rebuilds both graphs (about
  1 ms). Readiness changes without a new graph («Configure»), and a worker with no state can never answer with a stale
  one. It imports only `currencyGraph.ts`: never the store or `$lib/api`, which a worker bundle cannot load.
- **Answers can arrive out of order.** `FxProviderSelect` discards an answer for a pair that is no longer the one
  shown.

## Consequences

- EUR→USD on the wave-2 catalogue: 329 chains instead of 201 625, in 0.59 ms. A sweep of all 32 942 pairs of that
  catalogue: at most 1 616 chains, the slowest pair about 30 ms (pairs with a single level, which search to 4).
- The XDR lot (L39) later added a node with eleven providers; its plan asked to repeat the sweep, and no record of
  that re-measure was found (10/12/2026).
- Browser re-measure after wave 2 (L37c, real catalogues): the worst pair was MXN→INR, no direct route, 29 chains at
  2 steps and 693 at 3, 200 drawn; first open of other pairs 0.08–0.27 s; no crash.
- Later (04/12/2026, `dd4aaf3c5`) the graph store reads the shared provider catalogue instead of its own request.
- The window itself does not change (D11, by design): the same groups, the same order inside a group (the DFS
  order), the same labels. The kind of rate is written only in each provider's own texts.

## Source files

| Role | Path |
|------|------|
| Depth rule, pruned DFS | `frontend/src/lib/utils/currency/currencyGraph.ts` |
| Worker and its pool | `frontend/src/lib/workers/currencyRoutes.worker.ts`, `frontend/src/lib/workers/currencyRoutesPool.ts` |
| Route window, 200 per group | `frontend/src/lib/components/ui/select/FxProviderSelect.svelte` |
| Graph store | `frontend/src/lib/stores/currencyGraphStore.ts` |
| Scale fixture and measures | `frontend/src/lib/utils/currency/currencyGraph.scaleFixture.ts`, `frontend/src/lib/utils/currency/currencyGraph.scale.test.ts` |
| Depth rule tests | `frontend/src/lib/utils/currency/currencyGraph.depth.test.ts` |
| Chain algorithm developer page | `mkdocs_src/docs/developer/frontend/fx-chain-algorithm.md` |
