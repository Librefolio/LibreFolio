---
title: "Asset profile and enrichers"
category: entity
type: subsystem
date: 2026-11-19
tags: [backend, frontend, assets, profile, enrichers, plugins, history]
related:
  - entities/market-data-scheduler
  - entities/asset-sources-package
  - problems/layout-read-before-a-late-list
  - decisions/profile-replaces-classification-params
  - decisions/profile-row-rules-one-datum-per-day
  - decisions/enricher-reads-realign-sync-and-join
  - decisions/enricher-recognition-seeded-by-price-source
  - problems/read-join-green-by-chance-across-workers
  - sources/projects-68-82-87-62-65-asset-profile-2026-12
---

# Asset profile and enrichers

## Summary

The **profile** is an asset's descriptive data (description, countries, sectors, key figures such as TER, fund size,
yields, duration, and details by group), kept as a **history of steps**. Each row has a day from which it holds, who
gave it (an enricher or a user), and the read that confirmed it. **Enrichers** are the plugins that read it from
outside sources: justETF, Yahoo Finance, Borsa Italiana, ESMA (the FIRDS register, by ISIN), CoinGecko (crypto only),
and `mockenrich` in tests. Since 1.4 the profile also owns the description, the countries and the sectors that lived
in `classification_params` ([[decisions/profile-replaces-classification-params]]). An asset's enrichers are an ordered
dictionary: the first that gives a voice wins it, and a source down hands the voice to the next. Built by project 68
(release 1.4): A (store), B (bindings, read and merge, weekly job), C (plugins), D (read API, history), E (UI), F (docs).

## Details

### Backend

- **Catalogue.** Each voice declares its shape (number, percentage, amount, text, choice, map, date…), groups, whether
  it is a key figure, whether it is volatile, and its topic. The store refuses a value the catalogue does not accept,
  and B5 checks each voice before writing.
- **Store.** It writes only what changed, as a new step. «Dimentica» deletes rows as if never written, and sends back
  the `as_of` of the read the page showed. The row ids are not AUTOINCREMENT, so a page left open could otherwise
  delete a newer row that reused an id; the server refuses 409/404 as a typed result.
- **What makes a row** (87 B8, 68 D1d): only a change; one datum per day per source (the source's own last row of that
  day is overwritten, `read_on` kept, a new `created_at`); a hand row never; volatile voices are «Confirmed on …, not
  up to date» after 30 days without confirmation, read from `state[source].confirmed` (`freshness.py`) —
  [[decisions/profile-row-rules-one-datum-per-day]].
- **Bindings.** `asset_enrichers` holds two columns, so that the user and the reads never overwrite each other:
  - `config` is the user's ordered dictionary, written only by the user;
  - `state` is the last read and outcome of each plugin, written only by the reads.
- **Read and merge.** `read_bindings` runs the plugins together, each in `asyncio.to_thread`, with a one-hour cache
  (`enricher_read`, `READ_CACHE_TTL = 3600` since 87 B8, 02/12/2026); a read of a binding already in flight is joined
  (`_IN_FLIGHT`, `joined`, 87 B5), per process. `refresh_assets` merges and saves each asset in its own transaction.
- **Who reads.** The weekly job (default Saturday 03:00, `scheduler_profile_read_*`) has a second round after a
  `RATE_LIMITED` refusal. **Realign** on the Profile tab (87 B4/B7, replaced «Aggiorna» and the toolbar's Sync) opens
  `ProfileRealignModal` and uses `POST /assets/profile/refresh`. Sync on the Assets page reads prices and enrichers; the
  Overview's Sync reads prices only — [[decisions/enricher-reads-realign-sync-and-join]]. A save that sets the enrichers starts a
  background read. «Chiedi» (`POST /assets/profile/ask`) merges without saving.
- **Turned off or not configured** (`LIBREFOLIO_ENRICHERS_ENABLED`, `plugin_readiness()`). The binding and the state
  stay, and the read skips the enricher. Each refresh result counts `enrichers_read` (E6c2): the weekly job skips in
  silence, while Realign tells the user when nothing was read.
- **Recognition and search** (82): recognition runs when the enrichers window opens, also for an existing asset,
  seeded by the price assignment; «Search online» asks every covering enricher (`GET /assets/enrichers/search`, SSE) —
  [[decisions/enricher-recognition-seeded-by-price-source]].

### Frontend

- **Memory.** `profileStore.ts` loads the catalogue once and remembers each read per request; a write forgets the
  asset's reads.
- **The «Profilo» tab.**
  - Classification with a «dati al» day chooser, description, key figure cards and details.
  - **Realign** and **Edit data** (1.4 names; «Aggiorna» and «Modifica i dati» in the first version); without enrichers, the box «Nessun arricchitore configurato» with «Configura».
  - «Ultime variazioni»: one `ProfileChangesTable` with «Dimentica».
  - «Storia del dato», opened from the history clocks (`ProfileHistoryClock`) or a detail row: a chart only for
    numbers, and the same table.
  - Countries and sectors: `ProfileMapPanel` with Bars/Area charts (`ProfileMapBars`, `ProfileMapChart`); one icon
    per voice (`profileVoiceIcons`).
  - At the foot of the tab, `AssetEnricherSources` lists the enrichers by priority with a link to each source's page
    (82 ENR-LINK).
- **The asset window.** The «Arricchitori» button opens `AssetEnrichersModal`. At creation «Riconosci» runs and the
  automatic «Chiedi» fills the form; everything is saved with the asset (`enrichersOnOpen` opens it for «Configura»).

### Release 1.5 (12/2026)

- **«True from» and «Correct»**: a value by hand says since when it is true; a hand-written row can be corrected —
  [[decisions/profile-row-rules-one-datum-per-day]].
- **Versions over time**: the Classification card opens a panel with one lane per voice on a time axis. The «data as of» list
  above became a previous/next switcher. The chart is generic (`TimelineLanesChart.svelte`): lanes and spans in, no profile inside.
- **Coupons**: a bond's profile now feeds a calendar of its payments — [[entities/coupon-calendar]].

## Problems met

- [[problems/layout-read-before-a-late-list]] — a test read the form before the search sources' chips had pushed it down; the search
  now says when its list is `pending`.

## Source files

| Role | Path |
|------|------|
| Catalogue of the voices | `backend/app/services/assets/profile/catalogue.py` |
| Read, merge, refresh | `backend/app/services/enrichers/refresh.py` |
| Bindings (config, state) | `backend/app/services/enrichers/bindings.py` |
| Routes (ask, refresh, query, forget) | `backend/app/api/v1/assets/profile.py` |
| Enricher plugins | `backend/app/services/enricher_providers/` |
| Weekly read settings | `backend/app/services/platform/scheduler/settings.py` |
| Profile memory and calls | `frontend/src/lib/features/assets/profile/profileStore.ts` |
| «Profilo» tab | `frontend/src/lib/features/assets/detail/AssetProfileTab.svelte` |
| History window | `frontend/src/lib/features/assets/profile/ProfileHistoryModal.svelte` |
| Changes table | `frontend/src/lib/features/assets/profile/ProfileChangesTable.svelte` |
| Enrichers window | `frontend/src/lib/features/assets/enrichers/AssetEnrichersModal.svelte` |
| Developer guide | `mkdocs_src/docs/developer/architecture/patterns/enricher_plugin_guide/index.md` |
| Freshness of volatile voices | `backend/app/services/assets/profile/freshness.py` |
| Recognition cascade | `backend/app/services/enrichers/recognize.py` |
| Search over enrichers | `backend/app/services/enrichers/search.py` |
| Realign window | `frontend/src/lib/features/assets/profile/ProfileRealignModal.svelte` |
| «Search online» | `frontend/src/lib/features/assets/enrichers/EnricherOnlineSearch.svelte` |
| Tables, legacy copy, column drop | `backend/alembic/versions/006_release_1_4_0_schema.py` |
| User guide | the user guide's asset Profile page (index: `mkdocs_src/docs/user/index.en.md`) |
| Versions over time (1.5) | `frontend/src/lib/components/charts/TimelineLanesChart.svelte`, `frontend/src/lib/features/assets/profile/ProfileClassification.svelte` |
