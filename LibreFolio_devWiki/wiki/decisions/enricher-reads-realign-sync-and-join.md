---
title: "Who reads the enrichers, and how two reads share one call: Realign, Sync, the read after a save, the join"
category: decision
status: resolved
date: 2026-12-02
tags: [assets, profile, enrichers, cache, concurrency, sync, ux, release-1.4]
related:
  - entities/asset-profile-enrichers
  - decisions/profile-row-rules-one-datum-per-day
  - problems/read-join-green-by-chance-across-workers
  - concepts/cancellation-safe-inflight-deduplication
  - concepts/page-busy-refresh-button
  - sources/projects-68-82-87-62-65-asset-profile-2026-12
---

# Decision: when the enrichers are read, and how reads meet

## Summary

The enrichers are read by five paths, all through `read_bindings` in `services/enrichers/refresh.py`:

| Path | Where | Saves |
|------|-------|-------|
| The weekly job | scheduler, default Saturday 03:00 (`profile_read_*`) | yes |
| **Realign** | the Profile tab's toolbar, in place of Sync; a small window lists the asset's enrichers and reads on Start | yes |
| The read after a save | a `PATCH /assets` that sets `enrichers` starts `refresh_in_background` after the answer | yes |
| **Sync** on the Assets page | Sync All, the bulk Sync, a card's and a row's Sync: prices **and** an «Enrichers» section | yes |
| «Ask» | the profile window and asset creation (`POST /assets/profile/ask`) | no |

The Sync of an asset's **Overview** still syncs prices only (developer, 02/12/2026). Two rules keep these paths from
calling a source twice:

- **The read cache lasts one hour** (`READ_CACHE_TTL = 3600`, was 30 minutes; 87 B8, `ad8448786`). The key is the
  enricher and the whole binding; only `ok` and `not_found` are kept.
- **A read already in flight is joined** (87 B5, D-20, `574404335`). A read of the same enricher and binding, with its
  voices covered, waits for the running one (`_IN_FLIGHT`) and gets its outcome under its own owner, with
  `joined = true`. It is not counted against the call limit. If the running read stops before answering, the joiners
  read by themselves.

## Context

- After the developer saved an asset's enrichers, the page asked «Realign» while the read started by the save was
  still running: the same source was called twice, and the second read wrote nothing and said «nothing changed».
- The developer's feedback on the 25/11 nightly (D-16…D-20) asked that every sync the user starts reads prices and
  enrichers, and that «Refresh» on the Profile tab and «Sync» in the toolbar stop being two buttons for nearly the
  same thing.

## Options considered

1. **One exact outcome for the save and the Realign that follows** (B-7 as first written). Not possible: there are two
   saves (the asset, then its enrichers), the second read counts zero, the requests do not always meet, and with more
   than one uvicorn worker an in-memory join cannot see the other process.
2. **Join in `read_bindings`, and never count after a save** (chosen by the coordinator, «strada 1», 01/12/2026). The
   toast after a save says «Profile read from the enrichers», plus which sources did not answer, without a count.
3. **Realign and «Realign the profiles» never count a read done elsewhere** (B5b, B5c). An outcome `from_cache` or
   `joined` is a read made by another round: the notice drops the count, and a row of the bulk section says «read».

## Decision

- Realign replaces both «Refresh» and the toolbar's Sync on the Profile tab (B4). Without enrichers it is greyed and
  crossed out with the reason. Its tooltip says the last read. «Reload» reads the profile again too.
- Realign opens `ProfileRealignModal`: the asset's enrichers, those not active on this instance or still to
  configure, the sync window's **Timeout** field, and **Start** (B7).
- On the Assets page the same «Start Sync» reads prices and enrichers; assets without a price provider are included
  (`refreshIfEnriched`, `assetsWithEnrichers` in `profileEnrichers.ts`). This replaced the separate «Realign the
  profiles» button of the Sync All window (68 A5).
- `FAProfileReadOutcome` carries `from_cache` and `joined`; the frontend's `readElsewhere` reads both.

## Consequences

- **The join and the cache live in one process.** Another uvicorn worker reads by itself, and a second Realign on
  another worker may call the source again. Tests must not rely on two requests meeting:
  [[problems/read-join-green-by-chance-across-workers]].
- The cache module starts a thread at import (the TTL cache library): it is imported lazily from modules in the BRIM
  parse pool's forkserver preload chain (`services/assets/crud.py`).
- A browser tab kept the old profile after another writer changed it (the weekly read, a save, a merge): the page now
  forgets the asset's profile memory on each visit and after a merge (`forgetProfileOnVisit`, `forgetMergedAssets`,
  87 B6).

## Source files

| Role | Path |
|------|------|
| Read, cache, join, merge, refresh | `backend/app/services/enrichers/refresh.py` |
| Routes (ask, refresh, query, forget) | `backend/app/api/v1/assets/profile.py` |
| The read after a save | `backend/app/api/v1/assets/crud.py` |
| Weekly job settings | `backend/app/services/platform/scheduler/settings.py` |
| Realign window | `frontend/src/lib/features/assets/profile/ProfileRealignModal.svelte` |
| Realign logic | `frontend/src/lib/features/assets/profile/profileRealign.svelte.ts` |
| Notices without counts (`readElsewhere`, `bulkToast`) | `frontend/src/lib/features/assets/profile/profileRefresh.ts` |
| Who has enrichers | `frontend/src/lib/features/assets/profile/profileEnrichers.ts` |
| The «Enrichers» section of a sync | `frontend/src/lib/features/assets/profile/ProfileBulkRefreshSection.svelte` |
| Sync window of the Assets page | `frontend/src/lib/features/assets/AssetSyncModal.svelte` |
| Project 87 plan (B4–B8) | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/87_assetProfileUx/plan-phase02AssetProfileUx.prompt.md` |
