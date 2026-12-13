---
title: "The live-price poll marked every cached answer old each minute; a question can still be born stale"
category: problem
status: resolved
date: 2026-12-09
tags: [frontend, cache, portfolio-bus, live-polling, prices, performance, stale-while-revalidate, release-1.4, perf]
related:
  - concepts/prices-current-side-effect
  - concepts/stale-while-revalidate-page-cache
  - concepts/frontend-session-cache-map
  - problems/prices-current-sync-chain-empty-delta
  - decisions/transactions-trusted-ten-minutes
  - sources/perf-lanes-1-4-2026-12
---

# Problem: a poll that writes nothing aged everything

## Symptom

The Allocation tab got its session cache on 04/12/2026 (`27e9b9556`). The lane already warned that the saving would
last **at most one minute** on the Dashboard and on a broker's page. Coming back to the tab after a few minutes asked
the server again, though nothing had changed. The same held for the report, risk and lots answers, and for every
other cache that listened to the whole bus.

## Root Cause

`POST /assets/prices/current` is not read-only: it upserts today's candle
([[concepts/prices-current-side-effect]]). So rule E1 counted every answer as a portfolio write. The Dashboard polls it
every 60 s while the period ends today, and asset pages poll every 30 s. Each poll therefore sent a `mutation` on the
bus, and every listener marked its answers old.

The endpoint writes only when a provider's quote for today differs from the stored close. Most polls, and every poll
on a weekend or a closed market, write nothing.

## Solution

Two layers, both still in the code.

1. **Each cache filters by path** (04–05/12, PERF lanes). A cache that does not depend on today's price ignores
   `prices/current`:
   - the asset catalogue (`assetStore.changesCatalogue`);
   - profiles (`profileStore`, all of `/assets/prices*` and `/assets/events*`);
   - transaction rows (`transactionsFreshness`);
   - FX answers (`signalResultCache`, any non-FX mutation);
   - compared-asset returns (`calendarReturnAnswers`).
2. **The bus asks whether a number changed** (ALLOC-2, `fe94bbb19`, 09/12/2026, approved by the coordinator).
   `isPortfolioAffectingMutation` stays pure: `prices/current` is still «maybe a write». `notifyPortfolioMutation`
   then calls `currentPricesChanged()` (`currentPriceChange.ts`), which keeps `asset_id → {value, as_of_date}` for the
   session. The rules:

   | Item | Counts as a change? |
   |---|---|
   | first quote of an asset in the session | yes: nothing to compare with, and it may be the day's first candle |
   | same value (as a number: `102.5` = `102.50`) and same `as_of_date` | no |
   | `source: db:*` (the stored fallback), an `error`, an `error_code` such as `RATE_LIMITED`, a null or non-finite value | no, and what is held is not touched |
   | an answer that cannot be read | yes, as for the syncs |

   Any **other** signal (a sync that wrote, a manual price, «Refresh», a price catch-up) and an account change empty
   the held quotes. After a real write the stored close may differ, so the next poll must count again.

Measured on 09/12 with a probe that replayed the same quotes. A Dashboard left open sends the same requests before and
after: 10 in five minutes with live prices. The poller also stops after two minutes without input (decision 31). What
changes is the return: back on the Allocation tab after five polls, `POST /portfolio/allocation` dropped from 1 request
to **0**. Without a warm-up the first poll still invalidates once per session. That is the cost of «first quote counts».

## Still open (accepted limits)

- **The comparison sees answers, not what the server wrote.** The day's first candle depends on the server's `today`.
  The same quote and date across a server midnight can write a candle and send no signal.
- **A question can be born stale** (PERF-3, documented in the developer manual, `a70ad3561`). The Assets page polls
  as soon as it mounts when its period ends today, and so does an asset page with a provider. A question sent before
  that first answer lands is filed under the older mark and asked again on the next visit. The probe on 04/12 traced
  the asset lab: on a return, **0, 1 or 2** eligibility requests left, depending on the race. The lab waits for them,
  because `queryEligibility()` hands out no stale verdict. With a period that ends in the past nothing polls. That was
  read in the code and not measured. Since `fe94bbb19` a poll ages the caches only when it counts: the first poll of a
  session, the first poll after any other signal (a sync, «Refresh», a catch-up, which drop the held quotes), or a
  changed quote. Read in the code, not measured again after the fix.
- **A probe trap:** the lane's request blocker `**/api/v1/assets/prices/current` did not match the URL with
  `?range_start=…`. Its «poll blocked» column was really a second pass with the poll running, and was struck out. Check
  the server log before trusting a route block.

## Prevention

- A new cache that listens to the bus must say what it does with `prices/current`. Either it depends on today's price
  (report, risk, lots, allocation: they count a change) or it ignores the path.
- `isPortfolioAffectingMutation()` stays the single list of writes. A response-dependent rule goes in
  `notifyPortfolioMutation`, as for the syncs' `points_changed`.

## Source files

| Role | Path |
|------|------|
| Held quotes, `currentPricesChanged`, `forgetCurrentPrices` | `frontend/src/lib/stores/portfolio/currentPriceChange.ts` |
| Bus: classifier and the filter before dispatch | `frontend/src/lib/stores/portfolio/portfolioMutation.ts` |
| Tests | `frontend/src/lib/stores/portfolio/currentPriceChange.test.ts`, `frontend/src/lib/stores/portfolio/portfolioMutation.currentPrices.test.ts` |
| Allocation cache (where the saving was measured) | `frontend/src/lib/features/allocation/allocationCache.ts` |
| Backend writer of today's candle | `backend/app/services/assets/price_query.py` |
| Developer manual: bus table, «born stale» note | `mkdocs_src/docs/developer/frontend/state/domain-state.md` |
